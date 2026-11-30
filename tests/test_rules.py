import os, re, sys

# test_rules.py -- static proof for DESIGN-FINAL row 98 / SS2:
# the committed firestore.rules grants EXACTLY the decided
# posture -- per-uid read/write on progress/{uid}, and per-uid
# read/write on presence/{uid}/devices/{cid} (the per-device
# presence documents, agent decision A6), and nothing else
# anywhere. No browser, no network: the rules text is the
# artifact under test (row 98's stack-level audit of the deployed
# copy lives in design/STATE.md; this suite is the regression
# net that keeps the committed source text at the posture).

READER_DIR = os.environ.get("READER_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RULES = os.path.join(READER_DIR, "firestore.rules")

fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)) if extra else ""))
    if not cond: fails.append(name)

def main():
    check("R-rules firestore.rules exists at the repo root", os.path.isfile(RULES), RULES)
    if fails: return 1
    text = open(RULES).read()
    # strip comments so prose can never masquerade as a grant
    body = re.sub(r"//[^\n]*", "", text)

    check("R-rules rules_version is '2'", re.search(r"rules_version\s*=\s*'2'\s*;", body) is not None)
    check("R-rules the firestore service block is present", "service cloud.firestore" in body)

    allows = re.findall(r"allow\s+([^:;]+):\s*if\s+([^;]+);", body)
    check("R-rules exactly two allow statements exist (progress + presence devices)", len(allows) == 2, allows)
    for verbs_raw, cond in allows:
        verbs = {v.strip() for v in verbs_raw.split(",")}
        check("R-rules every grant is read + write", verbs == {"read", "write"}, verbs)
        cond_n = re.sub(r"\s+", " ", cond).strip()
        check("R-rules every grant is conditioned on the caller's own uid",
              cond_n == "request.auth != null && request.auth.uid == uid", cond_n)

    matches = re.findall(r"match\s+(\S+)\s*\{", body)
    check("R-rules match paths are exactly the database root, /progress/{uid} and /presence/{uid}/devices/{cid}",
          matches == ["/databases/{database}/documents", "/progress/{uid}", "/presence/{uid}/devices/{cid}"], matches)
    check("R-rules no wildcard document grant anywhere", "{document=**}" not in body and "**" not in body)
    check("R-rules no single-document presence grant remains (the retired /presence/{uid} shape)",
          "match /presence/{uid} {" not in body)
    check("R-rules no unconditional allow (every grant carries its condition)",
          re.search(r"allow\s+[^:;]+:\s*if\s+true", body) is None and "allow read, write;" not in body)

    print("\nRESULT:", "ALL PASS" if not fails else "FAILURES: " + ", ".join(fails))
    return 1 if fails else 0

sys.exit(main())
