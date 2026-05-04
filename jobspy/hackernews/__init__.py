from __future__ import annotations
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from jobspy.model import (
    JobPost,
    JobResponse,
    Site,
    Scraper,
    ScraperInput,
    Location,
    Country,
    DescriptionFormat,
)
from jobspy.util import (
    create_logger,
    markdown_converter,
    plain_converter,
)

log = create_logger("HackerNews")

class HackerNewsScraper(Scraper):
    def __init__(self, **kwargs):
        super().__init__(Site.HACKER_NEWS, **kwargs)
        self.algolia_api_url = "https://hn.algolia.com/api/v1"

    def scrape(self, scraper_input: ScraperInput) -> JobResponse:
        job_list: list[JobPost] = []
        
        # 1. Get the latest "Who is hiring" thread
        try:
            response = requests.get(
                f"{self.algolia_api_url}/search",
                params={
                    "tags": "story,author_whoishiring",
                    "query": "Who is hiring",
                    "hitsPerPage": 1
                },
                timeout=scraper_input.request_timeout
            )
            response.raise_for_status()
            hits = response.json().get("hits", [])
            if not hits:
                log.info("No 'Who is hiring' threads found.")
                return JobResponse(jobs=[])
            
            thread_id = hits[0]["objectID"]
            log.info(f"Scraping thread: {hits[0]['title']} (ID: {thread_id})")
        except Exception as e:
            log.error(f"Error fetching HN thread: {e}")
            return JobResponse(jobs=[])

        # 2. Fetch all comments from this thread
        try:
            # Algolia /items/ID returns the full comment tree
            response = requests.get(f"{self.algolia_api_url}/items/{thread_id}", timeout=scraper_input.request_timeout)
            response.raise_for_status()
            thread_data = response.json()
            comments = thread_data.get("children", [])
        except Exception as e:
            log.error(f"Error fetching HN comments: {e}")
            return JobResponse(jobs=[])

        for comment in comments:
            if len(job_list) >= scraper_input.results_wanted:
                break
                
            text_html = comment.get("text")
            if not text_html:
                continue
                
            # HN comments use <p> for paragraphs and other basic HTML
            # We want to filter by search_term if provided
            text_plain = BeautifulSoup(text_html, "html.parser").get_text(separator=" ")
            
            if scraper_input.search_term:
                if scraper_input.search_term.lower() not in text_plain.lower():
                    continue

            # Check for remote status if requested
            is_remote = "remote" in text_plain.lower()
            if scraper_input.is_remote and not is_remote:
                continue

            # Basic metadata extraction
            # HN format is often: Company | Title | Location | Remote/Onsite | Description
            header_line = text_plain.split("\n")[0]
            parts = [p.strip() for p in header_line.split("|")]
            
            company = parts[0] if len(parts) > 0 else "Hacker News Post"
            title = parts[1] if len(parts) > 1 else "Software Engineer"
            location_str = parts[2] if len(parts) > 2 else "Remote"
            
            # Formatting description
            description = text_html
            if scraper_input.description_format == DescriptionFormat.MARKDOWN:
                description = markdown_converter(text_html)
            elif scraper_input.description_format == DescriptionFormat.PLAIN:
                description = text_plain

            # Parse date
            date_posted = None
            try:
                date_posted = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00")).date()
            except:
                pass

            job_post = JobPost(
                id=f"hn-{comment['id']}",
                title=title,
                company_name=company,
                job_url=f"https://news.ycombinator.com/item?id={comment['id']}",
                location=Location(country=Country.WORLDWIDE, city=location_str),
                description=description,
                date_posted=date_posted,
                is_remote=is_remote,
            )
            job_list.append(job_post)

        return JobResponse(jobs=job_list)
