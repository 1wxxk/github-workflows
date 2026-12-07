"""Shared policy primitives: no credentials, network or repository writes."""
import re
from pathlib import PurePosixPath

STACKS = ("node", "gradle", "maven", "rust", "python")
PROFILES = ("lite", "standard", "production", "team")
GATE = "Shared CI required gate"
MANIFESTS = {"package.json":"node","build.gradle":"gradle","build.gradle.kts":"gradle",
             "pom.xml":"maven","Cargo.toml":"rust","pyproject.toml":"python",
             "requirements.txt":"python","setup.py":"python"}
BOOLS = {"gradle_integration","dependabot","full_docs_ci","semgrep","trivy","osv"}
OPTIONS = BOOLS | {"profile","stack","working_directory","java_version","node_version","python_version","coverage_min"}

def minimum_reviews(profile):
    if profile not in PROFILES:
        raise ValueError("Unknown profile")
    return int(profile == "team")

def quality_options(profile, coverage=None, integration=False, stack=None):
    minimum_reviews(profile)
    if coverage is None:
        coverage = 70 if profile == "production" else 0
    if type(coverage) is not int or not 0 <= coverage <= 100:
        raise ValueError("Coverage threshold must be an integer from 0 to 100")
    if profile == "production" and coverage < 70:
        raise ValueError("Production coverage minimum is 70%")
    if integration and stack != "gradle":
        raise ValueError("Integration option requires Gradle")
    return coverage, integration or (profile == "production" and stack == "gradle")

def settings(profile):
    minimum_reviews(profile)
    return {"delete_branch_on_merge": True, "allow_squash_merge": True,
            "allow_merge_commit": False, "allow_rebase_merge": False,
            "allow_auto_merge": profile != "lite"}

def required_checks(profile, semgrep=False, trivy=False, osv=False):
    minimum_reviews(profile)
    names = ["ci / verify", "security / scan"]
    if profile != "lite" or osv:
        names.append("dependency / scan")
    if profile != "lite":
        names.append("workflow-quality / verify")
    if profile in ("production","team"):
        names.append("pr-title / verify")
    if profile == "production":
        names.append("sbom / generate")
    if semgrep or trivy:
        names.append("source-analysis / scan")
    return names

def safe_directory(value):
    if not isinstance(value,str) or (value != "." and
        (not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)*",value)
         or any(part in (".","..") for part in value.split("/")))):
        raise ValueError("Invalid relative working directory")
    return value

def detect_stacks(paths):
    found = set()
    for path in paths:
        p = PurePosixPath(path)
        if p.name in MANIFESTS and not p.is_absolute() and not any(
            x in (".git",".github","node_modules","vendor","target","build","dist",".venv","..") for x in p.parts):
            directory = str(p.parent)
            try:
                safe_directory(directory)
            except ValueError:
                continue
            found.add((MANIFESTS[p.name],directory))
    return sorted(found)

def select_stack(paths):
    matches = detect_stacks(paths)
    if len(matches) != 1:
        raise ValueError("No unique stack: specify project config or preserve custom CI")
    return matches[0]

def validate_project(config, *, controller="personal"):
    if not isinstance(config,dict) or set(config)-OPTIONS:
        raise ValueError("Unknown project policy keys")
    result = dict(config)
    profile = result.setdefault("profile","team" if controller=="team" else "standard")
    if controller not in ("personal","team") or (controller=="team" and profile!="team"):
        raise ValueError("Team policy cannot be weakened")
    stack = result.get("stack")
    if stack not in STACKS:
        raise ValueError("Explicit supported stack required")
    result["working_directory"] = safe_directory(result.get("working_directory","."))
    for key in BOOLS & result.keys():
        if type(result[key]) is not bool:
            raise ValueError("Boolean required: "+key)
    for key, allowed in (("java_version",("gradle","maven")),("node_version",("node",)),("python_version",("python",))):
        if key in result and (stack not in allowed or not isinstance(result[key],str) or
                              not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}",result[key])):
            raise ValueError("Matching numeric runtime version required: "+key)
    if result["working_directory"]!="." and controller=="personal":
        raise ValueError("Nested project needs custom CI; scan all manifests")
    coverage,integration = quality_options(profile,result.get("coverage_min"),result.get("gradle_integration",False),stack)
    result.update(coverage_min=coverage,gradle_integration=integration)
    return result

def protection_availability(status,message=""):
    if status==200:
        return "available"
    if status==403 and re.search(r"upgrade to github (?:pro|team|enterprise)|make this repository public",message,re.I):
        return "plan-restricted"
    return "unknown"

def korean_pr(pr):
    return all(re.search(r"[\uac00-\ud7a3]",pr.get(k) or "") for k in ("title","body"))

def same_repo_pr(pr,branch):
    return (pr.get("state")=="OPEN" and pr.get("isDraft") is False
            and pr.get("isCrossRepository") is False and pr.get("baseRefName")==branch
            and bool(re.fullmatch(r"[0-9a-f]{40}",pr.get("headRefOid",""))))

def passed_checks(rollup,required,allow_skip=None):
    passed=set()
    for check in rollup:
        name=check.get("name") or check.get("context")
        outcome=check.get("conclusion") or check.get("state")
        if name and outcome=="SUCCESS":
            passed.add(name)
        elif outcome=="SKIPPED" and name not in required and allow_skip and allow_skip(name,check):
            continue
        else:
            raise ValueError("Check has not succeeded: "+str(name)+" ("+str(outcome)+")")
    if not set(required)<=passed:
        raise ValueError("Required checks missing: "+str(sorted(set(required)-passed)))
    return passed
