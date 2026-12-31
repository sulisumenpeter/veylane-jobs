"""Prepare one PRIVATE, review-only digest batch per Lagos calendar day.

This program has no email/provider client and never schedules or sends a
campaign. Its input is an approved aggregate, disjoint segment count report,
not personal data. Production dispatch requires separately approved durable
provider campaign claims, current quota reconciliation and verified delivery.
"""
import argparse
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo
import time
from newsletter_service import CATEGORIES, MARKETS, digest_jobs, digest_html, valid_https_origin

CAP=200
RESERVE=50
REPORT_MAX_AGE=30*60


def digest_key(category,market):
    return hashlib.sha256((category+"\x00"+market).encode()).hexdigest()[:24]


def validate_report(report, now):
    if not isinstance(report,dict) or set(report)!={"observed_at","remaining_daily_quota","segments"}:
        raise ValueError("Use the aggregate count report schema only.")
    observed=report["observed_at"]
    if type(observed) not in (int,float) or not math.isfinite(observed) or not 0<=now-observed<REPORT_MAX_AGE:
        raise ValueError("A current verified provider count report is required.")
    quota=report["remaining_daily_quota"]
    if type(quota) is not int or not 0<=quota<=300:
        raise ValueError("The provider's verified remaining free-tier quota is required.")
    rows=report["segments"]
    if not isinstance(rows,list) or len(rows)>len(CATEGORIES)*len(MARKETS):
        raise ValueError("Only exact non-overlapping preference segments are accepted.")
    seen=set();groups=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"category","market","confirmed_count"}:
            raise ValueError("Only aggregate confirmed-subscriber counts are accepted; no contact records.")
        category,market,count=row["category"],row["market"],row["confirmed_count"]
        if category not in CATEGORIES or market not in MARKETS or type(count) is not int or count<0:
            raise ValueError("Invalid segment.")
        key=(category,market)
        if key in seen:raise ValueError("Duplicate preference segment.")
        seen.add(key);groups.append((category,market,count))
    return groups, min(CAP,max(0,quota-RESERVE))


def verify_existing(target):
    manifest=json.loads((target/'manifest.json').read_text())
    if manifest.get('state')!='review_only_no_send':
        raise ValueError("Existing review manifest is not a recognized no-send batch.")
    for row in manifest['digests']:
        filename=row['file']
        if filename!=digest_key(row['category'],row['market'])+'.html':
            raise ValueError("Unexpected review artifact path.")
        body=(target/filename).read_bytes()
        if hashlib.sha256(body).hexdigest()!=row['sha256']:
            raise ValueError("Existing review artifact changed. Stop for human review.")
    return manifest


def prepare(feed,report,site_origin,destination,now=None):
    now=time.time() if now is None else now
    if not valid_https_origin(site_origin):raise ValueError("A verified HTTPS site origin is required.")
    groups,budget=validate_report(report,now)
    day=datetime.fromtimestamp(now,ZoneInfo('Africa/Lagos')).date().isoformat()
    destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=True)
    target=destination/day
    if target.exists():return verify_existing(target),True
    candidates=[]
    for category,market,count in groups:
        if not count:continue
        jobs=digest_jobs(feed,now,category,market)
        if not jobs:continue
        candidates.append((category,market,count,len(jobs)))
    planned=sum(row[2] for row in candidates)
    if planned>budget:
        raise ValueError("Potential recipient count exceeds conservative verified free-tier allowance; no batch was prepared.")
    entries=[]
    # Local review is atomic and idempotent; not a durable dispatch claim.
    with tempfile.TemporaryDirectory(dir=destination,prefix='.review-') as tmp:
        work=Path(tmp)
        for category,market,count,n in candidates:
            filename=digest_key(category,market)+'.html'
            body=digest_html(feed,site_origin,now=now,category=category,market=market).encode()
            (work/filename).write_bytes(body)
            entries.append(dict(category=category,market=market,confirmed_count=count,
                          job_count=n,file=filename,sha256=hashlib.sha256(body).hexdigest()))
        manifest=dict(day=day,state='review_only_no_send',planned_recipients=planned,
                      free_tier_review_cap=budget,digests=entries)
        (work/'manifest.json').write_text(json.dumps(manifest,indent=2))
        try:os.rename(work,target)
        except OSError:
            if target.exists():return verify_existing(target),True
            raise
    return manifest,False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--feed-file',required=True,type=Path)
    parser.add_argument('--aggregate-report',required=True,type=Path)
    parser.add_argument('--site-origin',required=True)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    manifest,reused=prepare(json.loads(args.feed_file.read_text()),
        json.loads(args.aggregate_report.read_text()),args.site_origin,args.out)
    print(json.dumps({'day':manifest['day'],'review_digests':len(manifest['digests']),
        'planned_recipients':manifest['planned_recipients'],'existing_batch':reused,
        'state':'review_only_no_send'}))


if __name__=='__main__':main()
