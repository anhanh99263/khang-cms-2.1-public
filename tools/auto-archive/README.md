# Khang Auto Archive Engine 1.0

Windows-first archival crawler for a site the operator is authorized to preserve.
The first target is the public Blogger site webngayxua.blogspot.com.

## Priorities

1. Find and save the 11 image-library album pages recovered from assets/list-hinh-anh.html, and their directly referenced images/GIFs first.
   The legacy web111-original.html is also parsed as an extra seed, including old TXT manifests that list remote images.
2. Crawl HTML pages on the target Blogger hostname only.
3. Save CSS, JavaScript, fonts, audio, video, Flash/SWF, and text resources directly referenced by pages.
4. Keep raw downloads unchanged and produce a separate offline copy with local links where possible.
5. Resume from the SQLite state database; record failures and missing resources instead of hiding them.

## Safety and scope

- This tool only requests publicly reachable HTTP/HTTPS URLs.
- It does not guess passwords, access private accounts, bypass authentication, exploit vulnerabilities, evade host protections, or perform privilege escalation.
- It follows links to HTML pages only on the configured target hostname.
- It may download a directly referenced external asset (for example an image hosted by Blogger/Googleusercontent or a linked TXT resource), but it does not crawl the external host as a website.
- The operator must have permission to preserve the site's content and must not republish third-party material without the relevant rights.
- Requests are sequential with a configurable delay. Start with the default delay and lower it only with the site owner's approval.

## Requirements

- Windows 10/11
- Python 3.10 or newer
- Internet access

## Run from PowerShell

From the repository root, run:

    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
    .\tools\auto-archive\run-archive.ps1

The launcher creates a local Python virtual environment, installs the two dependencies, and starts the crawler. The default output is D:\KHANG-ARCHIVE\WebNgayXua.

To run manually from the tools\auto-archive folder:

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe crawler.py --start-url https://webngayxua.blogspot.com/ --seed-file ..\..\web111-original.html --seed-file-extra ..\..\assets\list-hinh-anh.html --output D:\KHANG-ARCHIVE\WebNgayXua

If the source file is not present locally, omit --seed-file; the crawler still discovers URLs from the public home page, Blogger feed, sitemap, and pages it can reach.

## Output layout

    D:\KHANG-ARCHIVE\WebNgayXua\
      01_RAW_HTML\          downloaded HTML/XML source bytes
      02_RAW_ASSETS\        original images, CSS, JS, media and direct files
      03_OFFLINE_WEBSITE\   separate local-link copy for offline browsing
      04_REPORTS\
        manifest.jsonl
        crawl-report.csv
        summary.json
        ARCHIVE-INDEX.html
      state.sqlite3         resume state; keep this file

Run the same command again to resume. Successfully saved pages are parsed locally to rediscover links; successfully saved assets are not downloaded again. Failed items can be retried on a later run.

## Important limitations

- A crawler cannot retrieve files that the origin no longer serves, private server backups, deleted files, or content behind authentication.
- Some old Flash, embedded media, Blogger widgets, third-party scripts, and dynamically generated content may not work offline. The report will identify failed or external references.
- The crawler does not alter the CMS 2.1 website or upload the collected archive to GitHub. Review the local archive before deciding what to integrate or publish.
