import asyncio
import re

import httpx
from bs4 import BeautifulSoup

from app.models.schemas import ProblemData, SampleIO
from app.services.cache import get_cached, save_cache

BOJ_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}

SOLVED_AC_API = "https://solved.ac/api/v3/problem/show"

_last_request_time = 0.0


async def _rate_limit(delay: float = 1.0) -> None:
    global _last_request_time
    now = asyncio.get_event_loop().time()
    wait = delay - (now - _last_request_time)
    if wait > 0:
        await asyncio.sleep(wait)
    _last_request_time = asyncio.get_event_loop().time()


def _clean_html(element) -> str:
    if element is None:
        return ""
    return element.get_text(separator="\n", strip=True)


async def _fetch_solved_ac(client: httpx.AsyncClient, problem_id: int) -> dict:
    try:
        resp = await client.get(SOLVED_AC_API, params={"problemId": problem_id})
        if resp.status_code == 200:
            data = resp.json()
            tier_names = [
                "unrated",
                "bronze5", "bronze4", "bronze3", "bronze2", "bronze1",
                "silver5", "silver4", "silver3", "silver2", "silver1",
                "gold5", "gold4", "gold3", "gold2", "gold1",
                "platinum5", "platinum4", "platinum3", "platinum2", "platinum1",
                "diamond5", "diamond4", "diamond3", "diamond2", "diamond1",
                "ruby5", "ruby4", "ruby3", "ruby2", "ruby1",
            ]
            tier_level = data.get("level", 0)
            tier = tier_names[tier_level] if tier_level < len(tier_names) else "unknown"
            tags = [
                tag["displayNames"][0]["name"]
                for tag in data.get("tags", [])
                if tag.get("displayNames")
            ]
            return {"tier": tier, "tags": tags}
    except Exception:
        pass
    return {"tier": "", "tags": []}


async def fetch_problem(problem_id: int) -> ProblemData:
    cached = get_cached(problem_id)
    if cached is not None:
        return cached

    await _rate_limit()

    async with httpx.AsyncClient(headers=BOJ_HEADERS, follow_redirects=True) as client:
        resp = await client.get(f"https://www.acmicpc.net/problem/{problem_id}")
        if resp.status_code != 200:
            raise Exception(f"BOJ returned status {resp.status_code}")

        soup = BeautifulSoup(resp.text, "html.parser")

        title = _clean_html(soup.select_one("#problem_title"))
        description = _clean_html(soup.select_one("#problem_description"))
        input_desc = _clean_html(soup.select_one("#problem_input"))
        output_desc = _clean_html(soup.select_one("#problem_output"))

        # Parse samples — BOJ uses <pre id="sample-input-1"> style IDs
        samples = []
        for i in range(1, 20):
            sin = soup.select_one(f"#sample-input-{i}")
            sout = soup.select_one(f"#sample-output-{i}")
            if sin is None or sout is None:
                break
            samples.append(SampleIO(
                input=sin.get_text(strip=True),
                output=sout.get_text(strip=True),
            ))

        # Parse limits from problem-info table
        time_limit = ""
        memory_limit = ""
        info_table = soup.select_one("#problem-info")
        if info_table:
            tds = info_table.select("td")
            if len(tds) >= 2:
                time_limit = tds[0].get_text(strip=True)
                memory_limit = tds[1].get_text(strip=True)

        # Fetch metadata from solved.ac
        meta = await _fetch_solved_ac(client, problem_id)

        problem = ProblemData(
            problem_id=problem_id,
            title=title,
            description=description,
            input_description=input_desc,
            output_description=output_desc,
            samples=samples,
            time_limit=time_limit,
            memory_limit=memory_limit,
            tier=meta["tier"],
            tags=meta["tags"],
        )

        save_cache(problem)
        return problem
