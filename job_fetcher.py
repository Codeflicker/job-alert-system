import requests
import feedparser
import json
import smtplib
import os
import re
from email.mime.text import MIMEText

# Load config
with open("config.json") as f:
    config = json.load(f)

keyword = config["keyword"]
experience_required = config["experience"]
location = config["location"]
domain_keywords = config["domain_keywords"]
receiver_email = config["email"]

# Load sent jobs
if os.path.exists("sent_jobs.json"):
    with open("sent_jobs.json") as f:
        sent_jobs = json.load(f)
else:
    sent_jobs = {}

# Build query
query = keyword + " (" + " OR ".join(domain_keywords) + ")"
rss_url = f"https://in.indeed.com/rss?q={query.replace(' ', '+')}&l={location}"

feed = feedparser.parse(rss_url)

new_jobs = []

def match_experience(text):
    pattern = r'(\d+)\+?\s*years?'
    matches = re.findall(pattern, text.lower())
    return any(int(m) >= experience_required for m in matches)

for entry in feed.entries:
    link = entry.link

    if link in sent_jobs:
        continue

    content = (entry.title + " " + entry.summary).lower()

    if not any(d.lower() in content for d in domain_keywords):
        continue

    if not match_experience(content):
        continue

    new_jobs.append({
        "title": entry.title,
        "link": link
    })

    sent_jobs[link] = True

# Save updated sent jobs
with open("sent_jobs.json", "w") as f:
    json.dump(sent_jobs, f)

# Send email if new jobs found
if new_jobs:
    body = "<h2>New Job Alerts</h2>"
    for job in new_jobs:
        body += f"<p><b>{job['title']}</b><br><a href='{job['link']}'>Apply Here</a></p>"

    msg = MIMEText(body, "html")
    msg["Subject"] = "Hourly Job Alerts"
    msg["From"] = os.environ["EMAIL_SENDER"]
    msg["To"] = receiver_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(os.environ["EMAIL_SENDER"], os.environ["EMAIL_PASSWORD"])
        server.send_message(msg)
