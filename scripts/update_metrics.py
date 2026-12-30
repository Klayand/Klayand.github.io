#!/usr/bin/env python3
"""Fetch public metrics and render a static site; retain each last good value."""
import argparse
import copy
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SCHOLAR = "https://scholar.google.com"
LIVE_CACHE = "https://klayand.github.io/data/metrics.json"
SHANGHAI = ZoneInfo("Asia/Shanghai")


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def date_value(value):
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("A metric timestamp must include its timezone")
    return date


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected a nonnegative integer count")
    return value


def parse_count(value):
    value = value.strip().replace(",", "")
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("Missing or invalid count")
    return int(value)


def normalize_title(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def request(url):
    headers = {"User-Agent": "Klayand-Homepage-Metrics/1.0", "Accept": "application/json,text/html"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as response:
        payload = response.read(5_000_001)
    if len(payload) > 5_000_000:
        raise ValueError("Source response exceeds the size limit")
    return payload


def scholar_url(profile_id):
    # Scholar allows the public profile but excludes URLs containing cstart.
    return SCHOLAR + "/citations?" + urllib.parse.urlencode({
        "user": profile_id, "hl": "en", "pagesize": 100,
    })


def paper_url(paper_id):
    return SCHOLAR + "/citations?" + urllib.parse.urlencode({
        "view_op": "view_citation", "hl": "en", "citation_for_view": paper_id,
        "user": paper_id.split(":")[0],
    })


def parse_scholar_page(payload, profile_id):
    # Let the HTML encoding declaration handle Scholar's ISO-8859-1 responses.
    soup = BeautifulSoup(payload, "html.parser")
    rows = soup.select("#gsc_rsb_st tr")
    totals = [row.select(".gsc_rsb_std")[0].get_text(strip=True)
              for row in rows if row.select(".gsc_rsb_std")]
    if len(totals) != 3 or not soup.select_one("#gsc_prf_in"):
        raise ValueError("Scholar did not return a complete public profile")
    metrics = dict(zip(("citations", "h_index", "i10_index"), map(parse_count, totals)))
    papers = {}
    for row in soup.select(".gsc_a_tr"):
        title = row.select_one(".gsc_a_at")
        cited = row.select_one(".gsc_a_ac")
        if title is None or cited is None or not title.get_text(strip=True):
            raise ValueError("Scholar returned an incomplete article row")
        query = urllib.parse.parse_qs(urllib.parse.urlparse(title.get("href", "")).query)
        paper_id = query.get("citation_for_view", [""])[0]
        if not paper_id.startswith(profile_id + ":") or paper_id in papers:
            raise ValueError("Unexpected or duplicate Scholar article identifier")
        raw_count = cited.get_text(strip=True)
        # Scholar leaves this cell empty for an indexed article with no citations.
        citations = 0 if raw_count == "" else parse_count(raw_count)
        papers[paper_id] = {"title": title.get_text(" ", strip=True), "citations": citations}
    if not papers:
        raise ValueError("Scholar returned an empty article list")
    more_button = soup.select_one("#gsc_bpf_more")
    more = not more_button.has_attr("disabled") if more_button else len(papers) >= 100
    return metrics, papers, more


def fetch_scholar(profile_id, fetch=request):
    totals, papers, more = parse_scholar_page(fetch(scholar_url(profile_id)), profile_id)
    if more:
        raise ValueError("Scholar did not show the full profile on its public page")
    return totals, papers


def validate_cache(data, config):
    if data.get("schema_version") != 1 or data.get("profile_id") != config["profile_id"]:
        raise ValueError("Unknown cache schema or profile")
    for group, field, allowed in (("github", "stars", config["github_repositories"]),
                                  ("huggingface", "downloads", config["huggingface_models"])):
        for key, value in data.get(group, {}).items():
            if key not in allowed:
                raise ValueError("Unexpected project in cache")
            count(value[field])
            date_value(value["updated_at"])
    scholar = data.get("scholar", {})
    if scholar.get("updated_at"):
        date_value(scholar["updated_at"])
        for field in ("citations", "h_index", "i10_index"):
            count(scholar["totals"][field])
        for key, value in scholar["papers"].items():
            if not key.startswith(config["profile_id"] + ":"):
                raise ValueError("Unexpected article in cache")
            count(value["citations"])
            date_value(value["updated_at"])
            if not isinstance(value["title"], str):
                raise ValueError("Missing article title")
    return data


def combine_cache(seed, published):
    result = copy.deepcopy(seed)
    for group in ("github", "huggingface"):
        for key, value in published.get(group, {}).items():
            old = result.setdefault(group, {}).get(key)
            if not old or date_value(value["updated_at"]) >= date_value(old["updated_at"]):
                result[group][key] = copy.deepcopy(value)
    if published.get("scholar", {}).get("updated_at"):
        if date_value(published["scholar"]["updated_at"]) >= date_value(result["scholar"]["updated_at"]):
            result["scholar"] = copy.deepcopy(published["scholar"])
    return result


def needs_refresh(entry, now, force):
    return force or not entry.get("updated_at") or date_value(now) - date_value(entry["updated_at"]) >= timedelta(hours=23)


def checked_today(entry, now):
    if not entry.get("updated_at"):
        return False
    return date_value(entry["updated_at"]).astimezone(SHANGHAI).date() == date_value(now).astimezone(SHANGHAI).date()


def scholar_snapshot(profile_id, now, fetch=request):
    totals, papers = fetch_scholar(profile_id, fetch)
    return {"profile_id": profile_id, "updated_at": now, "totals": totals, "papers": papers}


def accept_scholar(old, snapshot, profile_id, now):
    """Apply the same validation to direct reads and authenticated workflow inputs."""
    if snapshot["profile_id"] != profile_id:
        raise ValueError("Scholar profile does not match the homepage")
    stamp = snapshot["updated_at"]
    observed = date_value(stamp)
    if observed > date_value(now) + timedelta(minutes=5):
        raise ValueError("Scholar timestamp is in the future")
    if old.get("updated_at") and observed <= date_value(old["updated_at"]):
        return old
    papers = snapshot["papers"]
    previous = old.get("papers", {})
    active = {uid for uid, paper in previous.items() if paper.get("status") != "missing"}
    if not papers or len(active.intersection(papers)) < len(active) * 0.7:
        raise ValueError("Too few previously verified Scholar articles are present")
    totals = {k: count(snapshot["totals"][k]) for k in ("citations", "h_index", "i10_index")}
    if totals["citations"] == 0 and old.get("totals", {}).get("citations", 0) > 0:
        raise ValueError("Scholar unexpectedly returned zero total citations")
    merged = {key: dict(value, status="missing") for key, value in previous.items()}
    for key, paper in papers.items():
        if not key.startswith(profile_id + ":") or not isinstance(paper["title"], str) or not paper["title"].strip():
            raise ValueError("Invalid Scholar article")
        merged[key] = {"title": paper["title"], "citations": count(paper["citations"]),
                       "updated_at": stamp, "status": "ok"}
    return {"totals": totals, "papers": merged, "updated_at": stamp,
            "last_attempt_at": stamp, "status": "ok"}


def failed(entry, now, error):
    entry.update(last_attempt_at=now, status="cached", error=str(error)[:200])


def refresh(config, cache, now, fetch=request, force=False, snapshot=None, scheduled=False):
    data = copy.deepcopy(cache)
    for group, keylist, field in (("github", config["github_repositories"], "stars"),
                                  ("huggingface", config["huggingface_models"], "downloads")):
        for key in keylist:
            entry = data.setdefault(group, {}).setdefault(key, {})
            if not needs_refresh(entry, now, force or scheduled):
                continue
            try:
                url = "https://api.github.com/repos/" + key if group == "github" else "https://huggingface.co/api/models/" + key
                payload = json.loads(fetch(url))
                returned_id = payload.get("full_name" if group == "github" else "id")
                if returned_id != key:
                    raise ValueError("API returned a different repository")
                value = count(payload.get("stargazers_count" if group == "github" else "downloads"))
                data[group][key] = {field: value, "updated_at": now, "last_attempt_at": now, "status": "ok"}
            except (OSError, ValueError, KeyError, TypeError) as error:
                failed(entry, now, error)
    old = data.setdefault("scholar", {})
    due = not checked_today(old, now) if scheduled else needs_refresh(old, now, False)
    if snapshot is not None:
        data["scholar"] = accept_scholar(old, snapshot, config["profile_id"], now)
    elif force or due:
        try:
            fresh = scholar_snapshot(config["profile_id"], now, fetch)
            data["scholar"] = accept_scholar(old, fresh, config["profile_id"], now)
        except (OSError, ValueError, KeyError, TypeError) as error:
            failed(old, now, error)
    data["generated_at"] = now
    return data


def display_date(value):
    return date_value(value).astimezone(SHANGHAI).strftime("%d %b %Y").lstrip("0")


def set_date(node, stamp, soup):
    node.clear()
    tag = soup.new_tag("time", datetime=date_value(stamp).astimezone(SHANGHAI).date().isoformat())
    tag.string = display_date(stamp)
    node.append(tag)


def resolve_paper(key, title, config, papers):
    paper_id = config["papers"].get(key, {}).get("scholar_id")
    if paper_id:
        return (paper_id, papers[paper_id]) if paper_id in papers else (None, None)
    matches = [(uid, paper) for uid, paper in papers.items()
               if paper.get("status") != "missing" and normalize_title(paper["title"]) == normalize_title(title)]
    return matches[0] if len(matches) == 1 else (None, None)


def render_html(html, config, data):
    soup = BeautifulSoup(html, "html.parser")
    scholar = data["scholar"]
    for node in soup.select("[data-scholar-metric]"):
        node.string = f'{scholar["totals"][node["data-scholar-metric"]]:,}'
    snapshot = soup.select_one(".metrics-updated")
    set_date(snapshot, scholar["updated_at"], soup)
    snapshot.insert(0, "Updated: ")
    note = soup.select_one(".citation-update-note")
    set_date(note, scholar["updated_at"], soup)
    note.insert(0, "Google Scholar · Updated daily · Last successful update: ")
    if scholar.get("status") == "cached":
        note.append(" · Showing the last available figures.")

    for article in soup.select(".publication"):
        key = article["data-paper-id"]
        title = article.select_one("h3").get_text(" ", strip=True)
        uid, paper = resolve_paper(key, title, config, scholar["papers"])
        for previous in article.select(".paper-citation"):
            previous.decompose()
        badge = soup.new_tag("span", attrs={"class": "paper-citation"})
        if paper:
            link = soup.new_tag("a", href=paper_url(uid), target="_blank", rel="noopener")
            link.string = f'{paper["citations"]:,} ' + ("citation" if paper["citations"] == 1 else "citations")
            link["title"] = "Google Scholar · " + display_date(paper["updated_at"])
            if paper.get("status") == "missing":
                link["title"] += " · Last available count; article not found in latest profile"
            badge.append(link)
        else:
            badge["class"] = "paper-citation is-unavailable"
            badge.string = "Citations unavailable"
            badge["title"] = "No matching article has been verified in the public Google Scholar profile"
        article.select_one(".pub-meta").append(badge)

    for node in soup.select(".project-stat"):
        group = "github" if node.has_attr("data-github-repo") else "huggingface"
        key = node.get("data-github-repo") or node["data-hf-model"]
        entry = data[group].get(key, {})
        field = "stars" if group == "github" else "downloads"
        if field not in entry:
            node.decompose()
            continue
        node.select_one("strong").string = f'{entry[field]:,}'
        scope = "GitHub stars" if group == "github" else "Hugging Face downloads in the last month"
        description = f'{key}: {entry[field]:,} {scope} as of {display_date(entry["updated_at"])}'
        if "series stars" in node.get_text():
            description += "; shared series repository, not a version-specific count"
        if entry.get("status") == "cached":
            description += "; latest request unavailable, retaining last successful value"
        node["title"] = node["aria-label"] = description
    for node in soup.select(".project-stats"):
        node["aria-label"] = "Project metrics; each link includes its source and update date"
    project_note = soup.select_one(".project-metrics-note")
    set_date(project_note, data["generated_at"], soup)
    project_note.insert(0, "Stars and downloads update daily · Last checked: ")
    project_note.append(" · Hugging Face downloads: last month")
    if any(entry.get("status") == "cached" for group in ("github", "huggingface") for entry in data[group].values()):
        project_note.append(" · Some figures are from earlier updates.")
    return str(soup) + "\n"


def build(config, data, output):
    output.mkdir(parents=True, exist_ok=True)
    for filename in ("styles.css", "main.js", "robots.txt", "sitemap.xml", ".nojekyll"):
        shutil.copy2(ROOT / filename, output / filename)
    shutil.copytree(ROOT / "images", output / "images", dirs_exist_ok=True)
    (output / "data").mkdir(exist_ok=True)
    (output / "data/metrics.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    (output / "index.html").write_text(render_html((ROOT / "index.html").read_text(), config, data))


def published_cache(config, fetch=request):
    # An old CDN response can undo a recent recovery on the next deployment.
    for attempt in range(3):
        try:
            live = validate_cache(json.loads(fetch(f"{LIVE_CACHE}?check={time.time_ns()}")), config)
            if not live.get("scholar", {}).get("updated_at") or not live["scholar"].get("papers"):
                raise ValueError("Published Scholar snapshot is incomplete")
            return live
        except (OSError, ValueError, KeyError, TypeError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Render the checked-in snapshot without network requests")
    parser.add_argument("--force", action="store_true", help="Refresh even if the last success was less than 23 hours ago")
    parser.add_argument("--scheduled", action="store_true", help="Skip Scholar if already verified today in Shanghai")
    parser.add_argument("--output", type=Path, default=ROOT / "_site")
    args = parser.parse_args()
    config = json.loads((ROOT / "data/metrics-config.json").read_text())
    data = validate_cache(json.loads((ROOT / "data/metrics.json").read_text()), config)
    if not args.offline:
        try:
            live = published_cache(config)
            data = combine_cache(data, live)
        except (OSError, ValueError, KeyError, TypeError) as error:
            if os.environ.get("GITHUB_ACTIONS") == "true":
                raise RuntimeError("Cannot verify the latest live data. Keeping the current deployment.") from error
            print(f"Published cache unavailable; using checked-in snapshot: {error}")
        raw = os.environ.get("SCHOLAR_SNAPSHOT")
        data = refresh(config, data, timestamp(), force=args.force, scheduled=args.scheduled,
                       snapshot=json.loads(raw) if raw else None)
    build(config, data, args.output)
    available = sum(resolve_paper(key, info["title"], config, data["scholar"]["papers"])[1] is not None
                    for key, info in config["papers"].items())
    lines = [f"Scholar status: {data['scholar']['status']} ({data['scholar']['totals']['citations']} citations)",
             f"Paper citation counts: {available}/{len(config['papers'])}",
             f"Scholar last success: {data['scholar']['updated_at']}"]
    for group in ("github", "huggingface"):
        for key, entry in data[group].items():
            lines.append(f"{key}: {entry.get('status', 'ok')} (last success {entry.get('updated_at', 'never')})")
    for entry in [data["scholar"], *data["github"].values(), *data["huggingface"].values()]:
        if entry.get("status") == "cached":
            lines.append("::warning::Metrics refresh retained cached data: " + entry.get("error", "unavailable"))
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            summary.write("## Homepage metrics\n\n" + "\n".join("- " + line for line in lines) + "\n")


if __name__ == "__main__":
    main()
