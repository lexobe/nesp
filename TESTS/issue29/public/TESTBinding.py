"""TEST verify a stable, same-repository PR identity before or after merge."""
from datetime import datetime
import re

REPO = "lexobe/nesp"
RID = 1074535560
WORKFLOWS = {"ci.yml": 200195958, "formal.yml": 447307830, "testnet-rehearsal.yml": 447307837}


def require(ok, reason):
    if not ok:
        raise ValueError("TEST refused: " + reason)


def point(timestamp):
    require(isinstance(timestamp,str) and timestamp.endswith('Z'),"missing UTC timestamp")
    return datetime.fromisoformat(timestamp[:-1]+"+00:00")


def repository(repo):
    return repo.get("id")==RID and repo.get("full_name")==REPO


def same_commit(obj, expected, parents, tree, reason):
    require(obj["sha"]==expected and obj["tree"]["sha"]==tree
            and [x["sha"] for x in obj["parents"]]==parents, reason)


def merged_pr(number, pull, ref, merge, pin, tree):
    require(pull["number"]==number and pull["merged"] is True and pull["state"]=="closed"
            and pull["merge_commit_sha"]==pin and pull["base"]["ref"]=="main"
            and all(repository(pull[side]["repo"]) for side in ("base","head")), "merged PR identity")
    base, head = pull["base"]["sha"], pull["head"]["sha"]
    require(base!=head and pull["head"]["ref"]!="main" and ref["ref"]==f"refs/pull/{number}/head"
            and ref["object"]["type"]=="commit" and ref["object"]["sha"]==head,"PR ref or parent")
    require(point(pull["created_at"])<=point(pull["merged_at"]),"PR lifetime")
    same_commit(merge,pin,[base,head],tree,"main parents or merge tree")
    return dict(pr=number, branch=pull["head"]["ref"], head=head, base=base,
                pin=pin, tree=tree, created=pull["created_at"], merged=pull["merged_at"])


def tested_commit(context, merge, sha):
    same_commit(merge,sha,[context["base"],context["head"]],context["tree"],"PR test merge tree or parents")


def association(refs,ctx):
    # A closed PR may disappear from the relation list. Only a real empty
    # array is admissible. The stable checks below remain mandatory in both cases.
    require(isinstance(refs,list) and len(refs)<=1,"PR binding list")
    if refs:
        item=refs[0]
        require(item.get("number")==ctx["pr"],"PR binding number")
        for side,branch in (("base","main"),("head",ctx["branch"])):
            value=item.get(side) or {}
            require(value.get("sha")==ctx[side] and value.get("ref")==branch
                    and (value.get("repo") or {}).get("id")==RID,"PR binding "+side)


def bound_run(filename,event,source,ctx,query,direct):
    require(event in ("pull_request","push") and filename in WORKFLOWS,"workflow scope")
    require(len(query["workflow_runs"])==query["total_count"]==1,"ambiguous workflow runs")
    run=query["workflow_runs"][0]
    is_pr=event=="pull_request"
    branch=ctx["branch"] if is_pr else "main"
    require(source==ctx["head" if is_pr else "pin"],"source binding")
    for row in (run,direct):
        require(type(row["id"]) is int and row["id"]>0 and row["run_attempt"]==1
                and row["workflow_id"]==WORKFLOWS[filename]
                and row["path"]==".github/workflows/"+filename and row["event"]==event
                and row["head_sha"]==source and row["head_branch"]==branch
                and row["status"]=="completed" and row["conclusion"]=="success"
                and repository(row["repository"]) and repository(row["head_repository"]),
                filename+" workflow source or outcome")
        created=point(row["created_at"])
        if is_pr:
            association(row.get("pull_requests"),ctx)
            require(point(ctx["created"])<=created<=point(ctx["merged"]),"outside PR lifetime")
        else:
            require(created>=point(ctx["merged"]),"pre-merge push")
    require(run["id"]==direct["id"] and run["created_at"]==direct["created_at"],"run lookup mismatch")
    return direct


def bound_jobs(filename,ctx,run,jobs,required):
    rows=jobs["jobs"]
    require(len(rows)==jobs["total_count"]==len({j["id"] for j in rows})==len(required)
            and {j["name"] for j in rows}==set(required),filename+" job inventory")
    for j in rows:
        require(j["head_sha"]==run["head_sha"] and j["head_branch"]==run["head_branch"]
                and j["run_id"]==run["id"] and j["run_attempt"]==run["run_attempt"]
                and j["status"]=="completed" and j["conclusion"]=="success"
                and point(run["created_at"])<=point(j["started_at"])<=point(j["completed_at"])
                and (run["event"]=="push" or point(j["completed_at"])<=point(ctx["merged"])),
                filename+" job binding: "+j["name"])


def bound_artifact(asset,run):
    row=asset["workflow_run"]
    require(row["id"]==run["id"] and row["head_sha"]==run["head_sha"]
            and row["head_branch"]==run["head_branch"]
            and row["repository_id"]==row["head_repository_id"]==RID
            and not asset["expired"] and re.fullmatch("sha256:[0-9a-f]{64}",asset["digest"]),
            "artifact run or repository binding")
