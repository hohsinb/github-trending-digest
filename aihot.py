"""
AI 日报 — AI HOT API 直发，零 LLM 零幻觉
数据源: https://aihot.news
"""
import os
import sys
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta

MAIL_USER = os.getenv("MAIL_USER", "")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
MAIL_TO = os.getenv("MAIL_TO") or MAIL_USER
SMTP_HOST = os.getenv("SMTP_HOST") or "smtp.gmail.com"
SMTP_PORT = int(os.getenv("SMTP_PORT") or "465")

BEIJING = timezone(timedelta(hours=8))

# 接口 2026-12 变更：/api/public/daily 已下线，改为 /api/v1/items
# 站点 WAF 会按请求头放行，必须带完整浏览器头，否则返回 567
API_ITEMS = "https://aihot.news/api/v1/items?window=24h&limit=20"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, application/xml, text/xml, text/html, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

CATEGORY_LABELS = {
    "ai-models": "模型发布",
    "ai-products": "AI 产品",
    "industry": "行业动态",
    "paper": "论文研究",
    "tip": "实用技巧",
    "opinion": "观点评论",
}
CATEGORY_ORDER = ["ai-models", "ai-products", "industry", "paper", "tip", "opinion"]


def fetch_daily():
    resp = requests.get(API_ITEMS, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json().get("items", [])


def build_html(items):
    date_str = datetime.now(BEIJING).strftime("%Y-%m-%d")

    parts = [f"""<h2 style="color:#1a1a2e;margin:0 0 4px;">🤖 AI 日报 | {date_str}</h2>
<p style="color:#999;font-size:12px;margin:0 0 16px;">来源: AI HOT (aihot.news) · 过去 24 小时精选 · 共 {len(items)} 条</p>
<hr style="border:1px solid #eee;">"""]

    grouped = {}
    for item in items:
        grouped.setdefault(item.get("category") or "other", []).append(item)

    ordered = [c for c in CATEGORY_ORDER if c in grouped]
    ordered += [c for c in grouped if c not in CATEGORY_ORDER]

    for cat in ordered:
        label = CATEGORY_LABELS.get(cat, "其他")
        parts.append(
            f'<h3 style="color:#1a1a2e;margin:20px 0 8px;border-left:4px solid #3498db;'
            f'padding-left:10px;">{label}</h3>'
        )
        for item in grouped[cat]:
            title = item.get("title", "")
            summary = item.get("summary") or ""
            links = item.get("links") or {}
            url = links.get("original") or links.get("aihot") or ""
            source = (item.get("source") or {}).get("name", "")
            url_html = f' <a href="{url}" style="color:#3498db;font-size:12px;">[链接]</a>' if url else ""
            source_html = f' <span style="color:#999;font-size:11px;">({source})</span>' if source else ""
            parts.append(f"""<div style="margin:10px 0 14px;padding:10px 14px;background:#f8f9fa;border-radius:6px;">
<p style="margin:0 0 4px;font-weight:bold;font-size:14px;color:#1a1a2e;">{title}{url_html}{source_html}</p>
<p style="margin:0;font-size:13px;line-height:1.7;color:#555;">{summary[:400]}{'…' if len(summary) > 400 else ''}</p>
</div>""")

    parts.append(f"""<br><hr style="border:1px solid #eee;">
<p style="color:#999;font-size:12px;">每日自动推送 · 数据来自 AI HOT API</p>""")

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="max-width:720px;margin:0 auto;padding:20px;font-family:-apple-system,sans-serif;background:#fafafa;">
<div style="background:#fff;padding:24px 28px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,.08);">
{''.join(parts)}
</div></body></html>"""


def send_email(html_body):
    msg = MIMEMultipart("alternative")
    today = datetime.now(BEIJING).strftime("%Y-%m-%d")
    msg["Subject"] = f"🤖 AI 日报 | {today}"
    msg["From"] = MAIL_USER
    msg["To"] = MAIL_TO
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
        server.login(MAIL_USER, MAIL_PASSWORD)
        server.sendmail(MAIL_USER, [MAIL_TO], msg.as_string())
    print(f"邮件已发送 → {MAIL_TO}")


def main():
    for var in ("MAIL_USER", "MAIL_PASSWORD"):
        if not os.getenv(var):
            sys.exit(f"缺少环境变量: {var}")

    print("1/2 获取 AI 日报...")
    items = fetch_daily()
    print(f"  {len(items)} 条资讯")

    print("2/2 发送邮件...")
    html = build_html(items)
    send_email(html)
    print("Done!")


if __name__ == "__main__":
    main()
