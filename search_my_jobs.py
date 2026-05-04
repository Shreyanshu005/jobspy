import csv
import pandas as pd
from jobspy import scrape_jobs
from datetime import datetime

def search_jobs():
    # Targeted search for freshers/interns in remote roles
    search_terms = [
        "Software Engineer Intern", 
        "Fullstack Intern", 
        "Frontend Intern", 
        "Backend Intern", 
        "iOS Intern",
        "Entry Level Software Engineer",
        "Junior Developer",
        "New Grad Software Engineer"
    ]
    location = "United States"
    results_wanted = 30
    hours_old = 168  # 7 days
    is_remote = True
    
    print(f"--- Starting Remote Entry-Level/Intern Search (Incl. HN) ---")
    print(f"Terms: {', '.join(search_terms)}")
    print(f"Location: {location} (Remote Only)")
    print(f"Max Results per (Site x Term): {results_wanted}")
    print(f"Search Window: {hours_old} hours")
    print("-" * 30)

    try:
        jobs = scrape_jobs(
            site_name=["indeed", "linkedin", "zip_recruiter", "hacker_news"],
            search_term=search_terms,
            location=location,
            distance=100,
            is_remote=is_remote,
            results_wanted=results_wanted,
            hours_old=hours_old,
            country_indeed='USA',
            verbose=1
        )
        
        print(f"\nSearch complete!")
        print(f"Total Unique Jobs Found: {len(jobs)}")
        
        if not jobs.empty:
            # Sort by date posted (newest first)
            # Handle possible NaT in date_posted
            jobs['date_posted'] = pd.to_datetime(jobs['date_posted'], errors='coerce')
            jobs = jobs.sort_values(by='date_posted', ascending=False)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"remote_jobs_with_hn_{timestamp}.csv"
            
            jobs.to_csv(filename, quoting=csv.QUOTE_NONNUMERIC, escapechar="\\", index=False)
            print(f"Results saved to: {filename}")
            
            # Show summary by site
            print("\nSummary by Site:")
            print(jobs['site'].value_counts())
            
            # Show top 10 newest jobs
            print("\nTop 10 Newest Remote Jobs:")
            print(jobs[["site", "title", "company", "date_posted"]].head(10))
        else:
            print("No jobs were found with the given criteria.")

    except Exception as e:
        print(f"\nCRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    search_jobs()
