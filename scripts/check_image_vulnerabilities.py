"""Enforce the container vulnerability policy."""

import json
import sys
from datetime import date
from pathlib import Path


def main():
    report = json.loads(Path(sys.argv[1]).read_text())
    policy = json.loads(Path(sys.argv[2]).read_text())

    exceptions = {
        (item["cve"], item["package"], item["version"])
        for item in policy["exceptions"]
    }

    expires = date.fromisoformat(policy["expires_on"])
    blocked = []
    accepted = []

    for result in report["Results"]:
        for vuln in result.get("Vulnerabilities") or []:
            severity = vuln["Severity"]
            key = (
                vuln["VulnerabilityID"],
                vuln["PkgName"],
                vuln["InstalledVersion"],
            )

            if severity not in {"HIGH", "CRITICAL"}:
                continue

            if (
                severity == "HIGH"
                and not vuln.get("FixedVersion")
                and key in exceptions
                and date.today() < expires
            ):
                accepted.append(key)
            else:
                blocked.append((severity, *key))

    print(f"Temporarily accepted: {len(accepted)}")
    print(f"Blocking findings: {len(blocked)}")

    for finding in blocked:
        print("BLOCKED:", *finding)

    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
