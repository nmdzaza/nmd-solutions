#!/usr/bin/env python3
"""
NMD Content Rotation Engine
Runs via GitHub Actions on schedule.
- If CLAUDE_API_KEY is set: generates fresh AI content
- Fallback: rotates pre-written NMD content bank
Posts to Telegram groups based on JOB_TYPE env var.
"""

import os
import sys
import json
import random
import requests
from datetime import datetime

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "-1002425332924")
CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY", "")
JOB_TYPE = os.environ.get("JOB_TYPE", "content_blast")

# All 5 group IDs
GROUPS = {
    "nmd_main":    "-1002425332924",
    "zaza_chat":   "-1002467661312",
    "shelf_corp":  "-1002841942494",
    "hidden_books":"-1003789047966",
    "nmd_market":  "-1002972310148",
}

# ─── PRE-WRITTEN CONTENT BANKS ────────────────────────────────────────────────

CREDIT_TIPS = [
    "🔥 CREDIT TIP: Pay your statement balance — not just the minimum. Your utilization is calculated at statement close, not due date. Lower balance = higher score. #CreditRepair #NMDZaza",
    "💳 Did you know? Having 3 credit cards at under 10% utilization each can add 40-80 points to your score. Diversification is key. DM @ScoreBoostByNMDBot to get started.",
    "🧹 SCORE BOOST: Negative items older than 7 years MUST be removed by law under the FCRA. If they're still showing — that's a violation and you can dispute it TODAY. Hit @ScoreBoostByNMDBot",
    "📈 The fastest way to build credit in 2026: 1) Authorized user on old account 2) Secured card 3) Credit builder loan. All three at once = 90-day score jump. #ThecreditGoat",
    "⚠️ ALERT: Soft pulls NEVER affect your score. Hard pulls do — but only for 12 months. Don't let any company scare you out of applying. Know your rights. #NMDZaza",
    "🏦 Banks don't want you to know this: A $500 secured card used at 9% utilization ($45/month) paid in full = same score impact as a $10,000 card. It's the RATIO that matters.",
    "💡 Credit score formula: Payment History 35% | Utilization 30% | Age 15% | Mix 10% | New Credit 10%. Focus on the top 2 = biggest gains. @ScoreBoostByNMDBot",
    "🐐 The Credit Goat says: Stop closing old cards. Every card you close REDUCES your available credit = utilization goes UP = score goes DOWN. Keep them open, spend $1/month.",
    "🚨 CFPB UPDATE 2026: $1.8 BILLION returned to credit fraud victims. If you've been sold fake 'credit repair' — you may be owed money. Real repair = disputing, not paying for a new SSN.",
    "✅ 90-day credit plan: Month 1 — dispute all errors. Month 2 — add authorized user + secured card. Month 3 — pay everything to under 10%. Average result: +67 points. DM us.",
]

SHELF_CORP_CONTENT = [
    "🏢 SHELF CORP 101: A shelf corp is an aged company that's never done business. It comes with DUNS, EIN, years of history. Lenders see it as established = better funding terms.",
    "💼 Business credit tip: Your EIN has its OWN credit profile separate from your SSN. Build it right and you can get $50K-$250K in business credit without touching your personal score.",
    "📊 The 5 vendors that report to Dun & Bradstreet without pulling personal credit: Uline, Grainger, Quill, Crown Office Supplies, Summa Office Supplies. Start here. #ShelfCorp",
    "🔑 Net-30 accounts are the foundation of business credit. 5 Net-30 accounts paid on time = Paydex score of 80+ in 90 days. That opens the door to revolving credit lines.",
    "💰 Business funding stack in order: 1) EIN + business address 2) Net-30 vendors 3) Store cards (Staples, Office Depot) 4) Fleet cards 5) Business Visa/MC. Follow the sequence.",
    "🏛️ Shelf corps with 2+ years age qualify for SBA loans, business lines of credit, and commercial real estate financing. Age = credibility in the banking system.",
    "⚡ Quick win: Register your business on Google, Yelp, and BBB. These listings verify your business exists. Most lenders check these BEFORE they check your credit.",
    "📋 Building business credit checklist: ✅ LLC or Corp formed ✅ EIN from IRS ✅ Business bank account (NOT personal) ✅ Business phone ✅ Business address ✅ DUNS number (free)",
]

AI_TOOLS_CONTENT = [
    "🤖 NMD Solutions update: We just wired Claude AI into 75 custom skills — from lead generation to contract review to social content blasts. One setup, automated everything.",
    "⚡ What we built this week: A single Telegram command that posts original AI-generated content to Discord (14 channels), Bluesky, Tumblr, and Telegram simultaneously. One tap.",
    "🛠️ The future of business is AI employees that never sleep. Our system runs 9 scheduled tasks daily — lead gen, content, outreach, follow-up — all autonomous. #NMDSolutions",
    "💡 Real talk: You don't need to code. Claude AI can build your entire business automation stack through conversation. That's exactly what NMD Solutions installs for you.",
    "🚀 Car dealerships using AI lead tools are closing 3x more conquest sales. We built the exact system. $500 setup, leads by hour 2. DM @nmdzaza to see the demo.",
    "📈 Law firms. Insurance agencies. Restaurants. Mortgage brokers. Every industry needs AI tools. NMD Solutions is expanding. Your industry is next. #AIForEveryone",
    "🔧 What's inside an NMD AI package: Custom skills for your industry + automated lead gen + content engine + CRM + weekly reports. All running inside Claude on your machine.",
    "🌐 We went from real estate proof-of-concept to 6 industry packages in 60 days. Car dealers, law firms, insurance, contractors, restaurants, mortgage. All live. All available now.",
]

MARKET_CONTENT = [
    "🛒 NMD MARKET is open! Buy and sell AI tools, leads, shelf corps, credit services, and business assets. Type /start to browse listings. @Zazanmd_assistant_bot",
    "📦 LISTED TODAY: NMD Solutions AI Setup Package — full Claude skill installation for your industry. One-time $500 setup. Includes 1-hour training. DM to claim.",
    "💸 WHOLESALE LEADS available: Pre-foreclosure, probate, tax delinquent — Maricopa County AZ. Fresh data, skip-traced. $50/lead or $150 for 5-pack. @Zazanmd_assistant_bot",
    "🔨 AUCTION: ScoreBoost credit sweep service — $29 flat. Results in 30-90 days. 100% FCRA-compliant disputes. Book your spot: @ScoreBoostByNMDBot",
    "🏆 TOP SELLER this week: AI Business Blueprint ($497) — the exact system Cameron used to build NMD Solutions from scratch. Includes all 75 skill files.",
]

HIDDEN_BOOKS_CONTENT = [
    "📚 MEMBER DROP: New resource just dropped in Hidden Books — the full shelf corp funding sequence, vendor list, and approval script. Check pinned messages.",
    "🔒 EXCLUSIVE: The credit repair letter templates that got 11 collections removed in 47 days. Not available anywhere else. Hidden Books members only.",
    "💎 This week's drop: The exact outreach sequence we use to pitch AI tools to car dealerships. 3-email sequence, subject lines included. Members check the channel.",
    "🎯 HIDDEN BOOKS exclusive: The 70% rule deal analyzer + Maricopa County probate portal tutorial. Step by step. Cameron recorded the walkthrough.",
    "📖 New drop: How to build a $5K/month automated income stream using Claude AI + Telegram bots. Full guide, no fluff. Paid members only.",
]

PRODUCT_CATALOG = [
    {
        "name": "ScoreBoost Credit Sweep",
        "price": "$29",
        "description": "FCRA-compliant disputes, results in 30-90 days",
        "cta": "@ScoreBoostByNMDBot"
    },
    {
        "name": "Build Your First AI Skill",
        "price": "$97",
        "description": "Learn to build Claude skills for any business",
        "cta": "@nmdzaza"
    },
    {
        "name": "Claude Skills Bootcamp",
        "price": "$297",
        "description": "Full bootcamp — build your entire AI stack",
        "cta": "@nmdzaza"
    },
    {
        "name": "AI Business Setup Blueprint",
        "price": "$497",
        "description": "The exact system Cameron used to build NMD Solutions",
        "cta": "@nmdzaza"
    },
    {
        "name": "Real Estate AI Suite",
        "price": "$1,500",
        "description": "20+ skills: lead gen, comps, deal analysis, outreach",
        "cta": "@nmdzaza"
    },
    {
        "name": "Car Dealer AI Suite",
        "price": "$1,500",
        "description": "Conquest leads, subprime buyers, follow-up automation",
        "cta": "@nmdzaza"
    },
    {
        "name": "Law Firm AI Suite",
        "price": "$1,500",
        "description": "Client intake, case research, document drafting",
        "cta": "@nmdzaza"
    },
    {
        "name": "Full Stack — All 6 Industries",
        "price": "$3,000",
        "description": "Every suite, market exclusivity, 1-on-1 setup",
        "cta": "@nmdzaza"
    },
    {
        "name": "Territory Lock",
        "price": "$200/mo",
        "description": "Lock your market — no competitor gets your zip codes",
        "cta": "@nmdzaza"
    },
    {
        "name": "Hidden Books Membership",
        "price": "Gumroad",
        "description": "Exclusive resources, scripts, templates, weekly drops",
        "cta": "nmdzaza.gumroad.com/l/qigwm"
    },
]

# ─── CLAUDE API CONTENT GENERATION ────────────────────────────────────────────

def generate_with_claude(prompt: str) -> str:
    """Call Claude API to generate content if key is available."""
    if not CLAUDE_API_KEY:
        return ""
    try:
        headers = {
            "x-api-key": CLAUDE_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        data = {
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": 400,
            "messages": [{"role": "user", "content": prompt}]
        }
        r = requests.post("https://api.anthropic.com/v1/messages", headers=headers, json=data, timeout=30)
        if r.status_code == 200:
            return r.json()["content"][0]["text"].strip()
    except Exception as e:
        print(f"Claude API error: {e}")
    return ""

# ─── TELEGRAM POSTING ──────────────────────────────────────────────────────────

def send_telegram(chat_id: str, text: str, parse_mode: str = "HTML") -> bool:
    if not BOT_TOKEN:
        print(f"[DRY RUN] Would post to {chat_id}: {text[:80]}...")
        return True
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    try:
        r = requests.post(url, json=payload, timeout=15)
        ok = r.json().get("ok", False)
        if not ok:
            print(f"Telegram error for {chat_id}: {r.json()}")
        return ok
    except Exception as e:
        print(f"Request error: {e}")
        return False

def send_telegram_with_buttons(chat_id: str, text: str, buttons: list) -> bool:
    if not BOT_TOKEN:
        print(f"[DRY RUN] Would post with buttons to {chat_id}: {text[:80]}...")
        return True
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    keyboard = {"inline_keyboard": [[{"text": b["text"], "url": b["url"]}] for b in buttons]}
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "reply_markup": keyboard}
    try:
        r = requests.post(url, json=payload, timeout=15)
        return r.json().get("ok", False)
    except Exception as e:
        print(f"Request error: {e}")
        return False

# ─── JOB HANDLERS ─────────────────────────────────────────────────────────────

def job_content_blast():
    """Hourly: post credit/AI tip to NMD Main channel."""
    hour = datetime.utcnow().hour

    # Try Claude API first
    if CLAUDE_API_KEY:
        prompt = (
            "You are NMD ZAZA, The Credit Goat. Write a single punchy Telegram post "
            "(max 280 chars) about credit repair, AI tools, or business funding. "
            "Street-smart voice, no fluff. Include 1 CTA to @ScoreBoostByNMDBot or @nmdzaza. "
            "No hashtag spam. Just 2-3 max. Output only the post text."
        )
        content = generate_with_claude(prompt)

    # Fallback rotation
    if not CLAUDE_API_KEY or not content:
        pool = CREDIT_TIPS + AI_TOOLS_CONTENT
        # Use hour to rotate deterministically
        content = pool[hour % len(pool)]

    success = send_telegram(GROUPS["nmd_main"], content)
    print(f"content_blast → nmd_main: {'✅' if success else '❌'}")

def job_product_broadcast():
    """3x daily: rotate product ads to all groups."""
    hour = datetime.utcnow().hour
    product = PRODUCT_CATALOG[hour % len(PRODUCT_CATALOG)]

    text = (
        f"🔥 <b>{product['name']}</b>\n\n"
        f"{product['description']}\n\n"
        f"💰 <b>{product['price']}</b>\n\n"
        f"👉 DM {product['cta']} to get started"
    )

    buttons = [
        {"text": "💬 DM @nmdzaza", "url": "https://t.me/nmdzaza"},
        {"text": "🧹 ScoreBoost $29", "url": "https://t.me/ScoreBoostByNMDBot"},
    ]

    results = []
    for name, gid in GROUPS.items():
        ok = send_telegram_with_buttons(gid, text, buttons)
        results.append(f"{name}: {'✅' if ok else '❌'}")

    print("product_broadcast → " + " | ".join(results))

def job_shelf_content():
    """Post shelf corp / business credit content."""
    hour = datetime.utcnow().hour

    if CLAUDE_API_KEY:
        prompt = (
            "Write a Telegram post about shelf corporations or business credit building. "
            "Voice: knowledgeable, street-smart, NMD ZAZA brand. Max 300 chars. "
            "Include 1 CTA to @nmdzaza. Output only the post."
        )
        content = generate_with_claude(prompt)

    if not CLAUDE_API_KEY or not content:
        content = SHELF_CORP_CONTENT[hour % len(SHELF_CORP_CONTENT)]

    ok = send_telegram(GROUPS["shelf_corp"], content)
    print(f"shelf_content → shelf_corp: {'✅' if ok else '❌'}")

def job_market_content():
    """Post marketplace listings/tips."""
    hour = datetime.utcnow().hour
    content = MARKET_CONTENT[hour % len(MARKET_CONTENT)]
    ok = send_telegram(GROUPS["nmd_market"], content)
    print(f"market_content → nmd_market: {'✅' if ok else '❌'}")

def job_hidden_books():
    """Post exclusive member content teaser."""
    hour = datetime.utcnow().hour
    content = HIDDEN_BOOKS_CONTENT[hour % len(HIDDEN_BOOKS_CONTENT)]
    ok = send_telegram(GROUPS["hidden_books"], content)
    print(f"hidden_books → hidden_books: {'✅' if ok else '❌'}")

def job_zaza_chat():
    """Post engagement content to ZAZA open chat."""
    hour = datetime.utcnow().hour

    if CLAUDE_API_KEY:
        prompt = (
            "Write a short engaging Telegram group post for NMD ZAZA's open chat. "
            "Topics: credit wins, AI tools, motivation, real estate, business. "
            "Conversational, street-smart, 1-2 sentences + a question to spark replies. "
            "Max 200 chars. Output only the post."
        )
        content = generate_with_claude(prompt)

    if not CLAUDE_API_KEY or not content:
        pool = CREDIT_TIPS + AI_TOOLS_CONTENT
        content = pool[(hour + 3) % len(pool)]

    ok = send_telegram(GROUPS["zaza_chat"], content)
    print(f"zaza_chat → zaza_chat: {'✅' if ok else '❌'}")

def job_morning_briefing():
    """Daily morning summary posted to NMD Main."""
    now = datetime.utcnow()
    text = (
        f"☀️ <b>NMD Morning Report — {now.strftime('%b %d, %Y')}</b>\n\n"
        f"🤖 All bots: WALL-E, ScoreBoost, NMD Market — running\n"
        f"📡 5 Telegram groups: active\n"
        f"🌐 Content engine: posting to all platforms\n"
        f"💼 NMD Solutions: open for business\n\n"
        f"👉 DM @nmdzaza for AI setup packages\n"
        f"🧹 Credit repair: @ScoreBoostByNMDBot ($29)"
    )
    ok = send_telegram(GROUPS["nmd_main"], text)
    print(f"morning_briefing → nmd_main: {'✅' if ok else '❌'}")

# ─── MAIN ──────────────────────────────────────────────────────────────────────

JOB_MAP = {
    "content_blast":    job_content_blast,
    "product_broadcast": job_product_broadcast,
    "shelf_content":    job_shelf_content,
    "market_content":   job_market_content,
    "hidden_books":     job_hidden_books,
    "zaza_chat":        job_zaza_chat,
    "morning_briefing": job_morning_briefing,
}

if __name__ == "__main__":
    job = JOB_TYPE if JOB_TYPE in JOB_MAP else "content_blast"
    print(f"[{datetime.utcnow().isoformat()}] Running job: {job} | Claude API: {'yes' if CLAUDE_API_KEY else 'no (fallback mode)'}")
    JOB_MAP[job]()
    print("Done.")
