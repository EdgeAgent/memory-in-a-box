"""Demo: seed a small, realistic memory and measure the packer.

The seed is a fictional one-person service business ("Harbourview
Roofing") with a month of accumulated memory: pricing facts, client
facts, decisions, failures, and five skills -- most of which are
irrelevant to any single task. The demo task is one real job the owner
does weekly. All numbers printed come out of the packer itself.
"""

from .api import MemoryBox

FACTS = [
    # (entity, claim, source, date, salience)
    ("Harbourview Roofing", "Residential roofing company, one crew of three, based in London, Ontario", "owner profile", "2026-10-30", 0.9),
    ("Pricing", "Full re-roof quoted flat per job after measurement, never per-hour", "owner decision", "2026-10-30", 0.9),
    ("Pricing", "Shingle tier A: architectural laminate, supplier cost $118 per square", "supplier invoice", "2026-11-02", 0.7),
    ("Pricing", "Shingle tier B: designer shingle, supplier cost $164 per square", "supplier invoice", "2026-11-02", 0.7),
    ("Pricing", "Tear-off and disposal billed at $45 per square", "owner decision", "2026-11-02", 0.8),
    ("Pricing", "Rush jobs inside 7 days carry a 15 percent surcharge", "owner decision", "2026-11-05", 0.6),
    ("Pricing", "Seniors discount is 5 percent, owner approval required", "owner decision", "2026-11-05", 0.5),
    ("Payments", "Deposit is 30 percent before materials are ordered", "owner decision", "2026-10-30", 0.9),
    ("Payments", "Balance due on completion day, card or e-transfer", "owner decision", "2026-10-30", 0.8),
    ("Payments", "No financing offered in-house; clients use their own lender", "owner decision", "2026-11-08", 0.4),
    ("Client: Maple St job", "Homeowner is Diane P., prefers email over phone", "job notes", "2026-11-10", 0.7),
    ("Client: Maple St job", "Roof measured 18 squares, pitch 6/12, one chimney flashing to replace", "field measurement", "2026-11-10", 0.9),
    ("Client: Maple St job", "Quote sent at $9,840 with tier A shingles on Nov 12", "sent email", "2026-11-12", 0.9),
    ("Client: Maple St job", "Homeowner asked about designer shingles in a follow-up on Nov 18", "client email", "2026-11-18", 0.8),
    ("Client: Elm Ave job", "Rental property, landlord pays by cheque, slow to respond", "job notes", "2026-11-03", 0.5),
    ("Client: Elm Ave job", "Quote sent at $7,250 on Nov 4, no reply after two nudges", "sent email", "2026-11-04", 0.6),
    ("Client: Birch Cres job", "Insurance job after storm damage, adjuster approval pending", "job notes", "2026-11-15", 0.6),
    ("Crew", "Lead hand is Marcus, certified for steep-slope work", "owner notes", "2026-10-30", 0.5),
    ("Crew", "No work booked on Sundays, owner rule", "owner decision", "2026-10-30", 0.6),
    ("Crew", "Crew day rate is $1,450 all-in", "owner decision", "2026-11-01", 0.6),
    ("Suppliers", "Shingles ordered from Rona Pro desk, account on 30-day terms", "supplier account", "2026-11-01", 0.5),
    ("Suppliers", "Underlayment supplier changed to BuildDirect in November", "owner decision", "2026-11-09", 0.4),
    ("Weather rule", "No tear-off starts when gusts over 50 km/h are forecast", "owner decision", "2026-11-06", 0.7),
    ("Warranty", "Workmanship warranty is 10 years, in writing on every invoice", "owner decision", "2026-10-30", 0.8),
    ("Warranty", "Manufacturer shingle warranty registered by the office, not the crew", "process note", "2026-11-07", 0.4),
    ("Marketing", "Facebook page posts one job photo set per week", "owner decision", "2026-11-11", 0.3),
    ("Marketing", "Referral credit is $100 to the referring client", "owner decision", "2026-11-11", 0.5),
    ("Office", "Quotes are numbered Q-2026-### in sequence", "process note", "2026-10-30", 0.4),
    ("Office", "Job photos stored per client folder before invoicing", "process note", "2026-11-13", 0.4),
    ("Taxes", "HST number on file, charged on all Ontario jobs", "accountant email", "2026-10-30", 0.5),
    ("Insurance", "Liability policy renews in March, broker is Halden Insurance", "broker email", "2026-11-14", 0.3),
    ("Vehicles", "Dump trailer plate renewed in October", "owner notes", "2026-10-31", 0.2),
    ("Vehicles", "Truck gets winter tires in the first week of December", "owner notes", "2026-11-16", 0.2),
]

EPISODES = [
    # (kind, text, source, ts)
    ("decided", "Switched the follow-up email tone: useful first, one clear next step, never 'just checking in'", "owner", "2026-11-05T09:00:00"),
    ("happened", "Maple St measurement visit completed, photos uploaded to the client folder", "crew report", "2026-11-10T15:30:00"),
    ("happened", "Sent the Maple St quote Q-2026-114 at $9,840", "sent email", "2026-11-12T10:05:00"),
    ("failed", "Elm Ave follow-up email bounced, landlord's inbox full", "mail system", "2026-11-13T08:12:00"),
    ("happened", "Diane from Maple St replied asking about designer shingle cost difference", "client email", "2026-11-18T19:44:00"),
    ("decided", "Designer shingle upgrades are quoted as a separate line so the base quote never moves", "owner", "2026-11-18T20:10:00"),
    ("happened", "Birch Cres adjuster asked for storm photos, sent the full set", "office log", "2026-11-16T11:20:00"),
    ("failed", "Tuesday tear-off postponed, gusts hit 62 km/h by noon", "weather log", "2026-11-17T12:00:00"),
    ("happened", "Rona Pro desk confirmed tier A stock for two more weeks", "supplier call", "2026-11-19T09:15:00"),
    ("decided", "Every quote follow-up goes out three days after the quote if there is no reply", "owner", "2026-11-06T08:00:00"),
    ("happened", "Referral credit paid to the Oak St client after their neighbour signed", "office log", "2026-11-20T14:00:00"),
    ("note", "Maple St neighbour asked for a business card during the measurement visit", "crew report", "2026-11-10T15:35:00"),
]

SKILLS = {
    "quote-follow-up": (
        ["follow-up", "followup", "quote", "email", "client"],
        "# Skill: quote follow-up email\n\n"
        "Purpose: write the follow-up email for a quote that has gone quiet.\n\n"
        "Rules:\n"
        "1. Open with something useful (a fact about their roof, weather timing, material stock), never 'just checking in'.\n"
        "2. Restate the quote total and number exactly as sent. Never change a price in a follow-up.\n"
        "3. If the client asked about an upgrade, quote it as a separate line (owner decision, Nov 18).\n"
        "4. One clear next step: a yes/no question the client can answer in one line.\n"
        "5. Sign off with the owner's name and the business phone number.\n"
        "6. Anything about price changes, discounts, or guarantees waits for the owner -- draft only.\n",
    ),
    "invoice-chase": (
        ["invoice", "payment", "overdue", "chase"],
        "# Skill: invoice chase\n\n"
        "Purpose: remind a client about an unpaid balance.\n\n"
        "Rules:\n"
        "1. First reminder at 3 days overdue, friendly, restate the amount and the completion date.\n"
        "2. Second reminder at 10 days, firmer, mention the warranty paperwork is held until balance clears.\n"
        "3. Never threaten. Anything past 21 days goes to the owner, not another email.\n",
    ),
    "job-photo-post": (
        ["photo", "facebook", "post", "marketing"],
        "# Skill: weekly job photo post\n\n"
        "Purpose: turn a finished job's photo set into the weekly Facebook post.\n\n"
        "Rules:\n"
        "1. Before/after pair first, detail shot second.\n"
        "2. Caption names the street area only, never the client's full address or name.\n"
        "3. End with one call to action: message the page for a free measurement.\n",
    ),
    "supplier-order": (
        ["supplier", "order", "shingles", "materials", "stock"],
        "# Skill: supplier order\n\n"
        "Purpose: build the materials order for a signed job.\n\n"
        "Rules:\n"
        "1. Order against the measured squares plus 10 percent waste.\n"
        "2. Tier A from the Rona Pro desk on the 30-day account.\n"
        "3. Confirm stock by phone before promising a start date.\n",
    ),
    "storm-response": (
        ["storm", "insurance", "adjuster", "damage"],
        "# Skill: storm damage response\n\n"
        "Purpose: handle an insurance job after storm damage.\n\n"
        "Rules:\n"
        "1. Photograph everything before touching the roof.\n"
        "2. Tarp first, quote second; the adjuster gets the full photo set.\n"
        "3. No repair scope is promised until adjuster approval lands.\n",
    ),
}

DEMO_TASK = ("Write the follow-up email to Diane about the Maple St quote, "
             "including the designer shingle upgrade as a separate line")
DEMO_BUDGET = 450


def seed(mem):
    for entity, claim, source, date, salience in FACTS:
        mem.remember(entity, claim, source=source, date=date, salience=salience)
    for kind, text, source, ts in EPISODES:
        mem.log(kind, text, source=source, ts=ts)
    import tempfile
    from pathlib import Path
    tmp = Path(tempfile.mkdtemp())
    for name, (triggers, body) in SKILLS.items():
        f = tmp / f"{name}.md"
        f.write_text(body, encoding="utf-8")
        mem.register_skill(name, str(f), triggers)
    return mem


def run_demo(path):
    mem = seed(MemoryBox.open(path))
    result = mem.pack(DEMO_TASK, budget=DEMO_BUDGET)
    mem.close()
    return result
