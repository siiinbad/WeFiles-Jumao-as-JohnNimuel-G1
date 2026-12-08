"""Rebuild the as-built SDD using the user's original PDF template.

Install requirements-docs.txt, then run python scripts/generate_sdd.py.
Content and reusable template assets live in scripts/report_assets/sdd/. No database,
.env, original Downloads file, browser or cloud access is needed to build it.
"""
from pathlib import Path
import json
import math
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, CondPageBreak, Flowable, Frame, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "scripts/report_assets/sdd"
OUTPUT = ROOT / "docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf"
DATA = json.loads((ASSETS / "sdd-data.json").read_text())
DEPLOYMENT = "https://we-files.onrender.com/"
REPOSITORY = "https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1"
WIDTH, HEIGHT = A4
MARGIN = 53.5
TOP = 56
BOTTOM = 36
CONTENT = WIDTH - 2 * MARGIN
INK = colors.black
BLUE = colors.Color(0.0588, 0.2784, 0.3804)
PALE = colors.HexColor("#D9E2F3")
RULE = colors.black
MUTED = colors.HexColor("#404040")

pdfmetrics.registerFont(TTFont("SDD", ASSETS / "Play-Regular.ttf"))
pdfmetrics.registerFont(TTFont("SDD-Bold", ASSETS / "Play-Bold.ttf"))
pdfmetrics.registerFontFamily("SDD", normal="SDD", bold="SDD-Bold",
                             italic="SDD", boldItalic="SDD-Bold")
STYLES = {
    "body": ParagraphStyle("body", fontName="SDD", fontSize=10.5, leading=14.5,
                           textColor=INK, alignment=TA_JUSTIFY, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="SDD", fontSize=9.2, leading=12.3,
                            textColor=INK, spaceAfter=8),
    "h1": ParagraphStyle("h1", fontName="SDD", fontSize=20, leading=25,
                         textColor=BLUE, spaceBefore=14, spaceAfter=26,
                         keepWithNext=True),
    "h2": ParagraphStyle("h2", fontName="SDD-Bold", fontSize=12.5, leading=16,
                         spaceBefore=9, spaceAfter=6, keepWithNext=True),
    "h3": ParagraphStyle("h3", fontName="SDD-Bold", fontSize=10.5, leading=14,
                         spaceBefore=6, spaceAfter=4, keepWithNext=True),
    "dict_title": ParagraphStyle("dict_title", fontName="SDD-Bold", fontSize=10.5, leading=14,
                                 spaceBefore=6, spaceAfter=4, keepWithNext=False),
    "cell": ParagraphStyle("cell", fontName="SDD", fontSize=8.8, leading=11.4,
                           textColor=INK, splitLongWords=True),
    "head": ParagraphStyle("head", fontName="SDD-Bold", fontSize=8.8, leading=11.4),
    "revision": ParagraphStyle("revision", fontName="SDD-Bold", fontSize=14,
                               leading=18, keepWithNext=True),
    "toc_title": ParagraphStyle("toc_title", fontName="SDD-Bold", fontSize=13,
                                leading=18, spaceBefore=24, spaceAfter=14),
    "toc_label": ParagraphStyle("toc_label", fontName="SDD", fontSize=13,
                                leading=18, textColor=BLUE, spaceAfter=12),
    "bullet": ParagraphStyle("bullet", fontName="SDD", fontSize=10.5, leading=14,
                             leftIndent=15, firstLineIndent=0, bulletIndent=6,
                             spaceAfter=3),
}


def p(text, style="body"):
    return Paragraph(text, STYLES[style])


def plain(text, style="body"):
    return p(escape(str(text)), style)


def table(headers, rows, widths, *, header_fill=PALE):
    data = [[value if isinstance(value, Flowable) else plain(value, "head") for value in headers]]
    data += [[value if isinstance(value, Flowable) else plain(value, "cell") for value in row] for row in rows]
    result = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("BOX", (0, 0), (-1, -1), 0.9, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if header_fill:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), header_fill))
    result.setStyle(TableStyle(commands))
    return result


def items(values, numbered=False):
    return [Paragraph(value, STYLES["bullet"],
                      bulletText=f"{i}." if numbered else "\u2022")
            for i, value in enumerate(values, 1)]


def heading(title, key=None):
    result = p(title, "h1")
    result.bookmark = key
    return result


class Checkmark(Flowable):
    def __init__(self):
        super().__init__()
        self.width, self.height = 12, 12

    def draw(self):
        self.canv.setStrokeColor(colors.black)
        self.canv.setLineWidth(1.2)
        self.canv.line(1, 5, 4, 2)
        self.canv.line(4, 2, 11, 11)


class Cover(Flowable):
    width, height = CONTENT, HEIGHT - TOP - BOTTOM - 1

    def drawOn(self, canvas, x, y, _sW=0):
        # Absolute positions reproduce the supplied template's original cover.
        c = canvas
        c.saveState()
        c.drawImage(str(ASSETS / "cit-university-banner.png"),
                    54.62, HEIGHT - 149.8, width=468, height=91.5, mask="auto")
        c.setFillColor(INK)
        c.setFont("SDD", 36)
        c.drawCentredString(WIDTH / 2, HEIGHT - 223.5, "CSIT327-G1")
        c.drawCentredString(WIDTH / 2, HEIGHT - 267, "Information Management 2")
        c.setStrokeColor(colors.HexColor("#808080"))
        c.setLineWidth(0.7)
        c.line(55, HEIGHT - 308.5, WIDTH - 59, HEIGHT - 308.5)
        c.line(55, HEIGHT - 405.5, WIDTH - 59, HEIGHT - 405.5)
        c.setFont("SDD-Bold", 28)
        c.drawCentredString(WIDTH / 2, HEIGHT - 359.5,
                           "Software Design Document (SDD)")
        c.setFont("SDD", 16)
        c.drawString(MARGIN, HEIGHT - 444, "Project Title: WeFiles")
        c.drawString(MARGIN, HEIGHT - 474,
                     "Prepared By: Jumao-as, John Nimuel A.")
        c.setFont("SDD", 12)
        c.drawString(MARGIN, HEIGHT - 502, "Section: G1")
        self.link(c, "Deployment Link:", DEPLOYMENT, 532, 547)
        self.link(c, "GitHub Repository Link:", REPOSITORY, 571, 586)
        c.setFillColor(INK)
        c.setFont("SDD", 16)
        c.drawString(MARGIN, HEIGHT - 624, "Version: " + DATA["version"])
        c.drawString(MARGIN, HEIGHT - 647, "Date: " + DATA["date"])
        c.drawString(MARGIN, HEIGHT - 670, "Status: " + DATA["release_status"])
        c.restoreState()

    def link(self, canvas, label, url, label_top, url_top):
        canvas.setFillColor(INK)
        canvas.setFont("SDD-Bold", 11)
        canvas.drawString(MARGIN, HEIGHT - label_top, label)
        canvas.setFillColor(BLUE)
        canvas.setFont("SDD", 10.5)
        baseline = HEIGHT - url_top
        canvas.drawString(MARGIN, baseline, url)
        length = pdfmetrics.stringWidth(url, "SDD", 10.5)
        canvas.linkURL(url, (MARGIN, baseline - 2, MARGIN + length, baseline + 11),
                       relative=0, thickness=0)


class ERD(Flowable):
    """Crow's foot notation for the actual tables; all edges are explicitly drawn."""

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.width, self.height = CONTENT, 565 * CONTENT / 511.27559055118115

    def node(self, x, y, w, h, title, fields):
        c = self.canv
        header = colors.HexColor("#203864")
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.6)
        c.rect(x, y, w, h, fill=1, stroke=1)
        c.setFillColor(header)
        c.rect(x, y + h - 25, w, 25, fill=1, stroke=1)
        c.setFillColor(colors.white)
        c.setFont("SDD-Bold", 9.1)
        c.drawString(x + 7, y + h - 16, title)
        row_height = (h - 25) / len(fields)
        for index, field in enumerate(fields):
            top = y + h - 25 - index * row_height
            c.setStrokeColor(colors.black)
            if index:
                c.line(x, top, x + w, top)
            marker = ""
            if field.startswith(("PK ", "FK ")):
                marker, field = field.split(" ", 1)
            c.line(x + 25, top, x + 25, top - row_height)
            c.setFillColor(INK)
            c.setFont("SDD-Bold", 8)
            c.drawString(x + 4, top - min(14, row_height - 3), marker)
            c.setFont("SDD", 8.2)
            if pdfmetrics.stringWidth(field, "SDD", 8.2) > w - 34:
                # Operational boxes have a wider span for their explanatory row.
                size = min(8.2, (w - 34) / pdfmetrics.stringWidth(field, "SDD", 1))
                c.setFont("SDD", size)
            c.drawString(x + 30, top - min(14, row_height - 3), field)

    def label(self, text, x, y):
        c = self.canv
        c.setFont("SDD", 8)
        c.setFillColor(MUTED)
        c.drawCentredString(x, y, text)

    def marker(self, point, other, kind):
        c = self.canv
        x, y = point
        dx, dy = other[0] - x, other[1] - y
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        nx, ny = -dy, dx

        def bar(distance):
            bx, by = x + dx * distance, y + dy * distance
            c.line(bx + nx * 5, by + ny * 5, bx - nx * 5, by - ny * 5)

        if "many" in kind:
            for sign in (-1, 1):
                c.line(x, y, x + dx * 11 + nx * 5 * sign, y + dy * 11 + ny * 5 * sign)
        else:
            bar(7)
        if kind.startswith("zero"):
            c.setFillColor(colors.white)
            c.circle(x + dx * 19, y + dy * 19, 3, fill=1, stroke=1)
        else:
            bar(16)

    def edge(self, points, start="one", end="zero-many", dashed=False):
        c = self.canv
        c.setStrokeColor(MUTED)
        c.setLineWidth(0.8)
        if dashed:
            c.setDash(3, 3)
        for first, second in zip(points, points[1:]):
            c.line(*first, *second)
        c.setDash()
        if not dashed:
            self.marker(points[0], points[1], start)
            self.marker(points[-1], points[-2], end)

    def draw(self):
        c = self.canv
        c.saveState()
        c.scale(CONTENT / 511.27559055118115, CONTENT / 511.27559055118115)
        if self.kind == "vault":
            self.node(0, 440, 200, 110, "accounts_user", ["PK id (bigint)", "username, email (unique)", "role, account_status", "session_version"])
            self.node(295, 440, 190, 110, "vault_folder", ["PK id (uuid)", "FK owner_id -> user", "FK parent_id -> folder (null)", "name, visibility"])
            self.node(295, 120, 215, 180, "vault_vaultfile", ["PK id (uuid)", "FK owner_id -> user", "FK folder_id -> folder", "blob (unique object key)", "name, original_name", "description, size_bytes", "content_type, timestamps"])
            self.node(0, 120, 200, 110, "vault_favorite", ["PK id (bigint)", "FK user_id -> user", "FK file_id -> file", "UNIQUE (user_id, file_id)"])
            self.node(0, 5, CONTENT, 70, "vault_storagedeletionjob (independent retry queue)", ["PK id; storage_key (unique); attempts; next_attempt_at; last_error_code", "No FK: the metadata record may already have been deleted."])
            self.edge([(200, 500), (295, 500)])
            self.label("owner", 247, 515)
            self.edge([(400, 440), (400, 300)])
            self.label("required folder", 454, 372)
            self.edge([(160, 440), (160, 365), (250, 365), (250, 235), (295, 235)])
            self.label("uploader", 205, 377)
            self.edge([(60, 440), (60, 230)])
            self.label("saved by", 100, 332)
            self.edge([(295, 165), (200, 165)])
            self.label("file", 247, 180)
            self.edge([(485, 530), (505, 530), (505, 465), (485, 465)], start="zero-one")
        else:
            self.node(150, 465, 210, 90, "accounts_user (same entity)", ["PK id; role; account_status", "session_version"])
            self.node(0, 310, 215, 100, "workspace_chatmessage", ["PK id", "FK sender_id -> user", "body; submission_id", "sender_label; created_at"])
            self.node(295, 310, 215, 100, "workspace_notification", ["PK id (uuid)", "FK recipient_id -> user", "kind; text; destination; times"])
            self.node(0, 140, 215, 100, "workspace_activitylog", ["PK id", "FK actor_id -> user (null)", "action; entity_type; entity_id", "actor_label; description; time"])
            self.node(295, 140, 215, 100, "django_session", ["PK session_key (varchar 40)", "session_data; expire_date", "User ID in payload; no user FK"])
            self.node(0, 5, 245, 85, "workspace_workspacesettings", ["PK id = 1", "max_upload_mib; storage_limit_mib (null)", "version; updated_at; no user FK"])
            self.node(270, 5, 240, 85, "workspace_ratelimitbucket", ["PK key (HMAC digest)", "started_at; count", "Independent; no user FK"])
            self.edge([(190, 465), (190, 435), (107, 435), (107, 410)])
            self.label("sender / PROTECT", 95, 449)
            self.edge([(320, 465), (320, 435), (402, 435), (402, 410)])
            self.label("recipient", 422, 449)
            self.edge([(255, 465), (255, 275), (107, 275), (107, 240)], start="zero-one")
            self.label("actor / SET_NULL", 113, 285)
            self.edge([(280, 465), (280, 275), (402, 275), (402, 240)], dashed=True)
            self.label("session payload only", 414, 285)
        c.restoreState()


ENTITY_DESCRIPTIONS = {
    "users": "Django Admin/Member accounts with approval, contact email and profile information.",
    "sessions": "Framework login session payload and expiry. User binding is in the payload, not a ForeignKey.",
    "folders": "Owned private/shared directories, with an optional parent and consistent sharing within a hierarchy.",
    "files": "File metadata and private Supabase Storage object key; exactly one folder and uploader.",
    "chat_messages": "One persistent group conversation with protected sender attribution; independent of files/folders.",
    "activity_logs": "Important authenticated and administrative actions, with an optional actor reference.",
    "system_settings": "Typed singleton upload/quota policy (id = 1), with a version for stale-form checks.",
    "favorites": "A user's saved file; unique user/file pair and visibility checked on access.",
    "notifications": "Recipient-scoped event notifications and read status.",
    "storage_deletions": "Durable private-object cleanup jobs, retained after file metadata is deleted.",
    "rate_limits": "HMAC-keyed request-throttle counters; no plaintext identity string.",
}

TABLE_NOTES = {
    "accounts_user": (
        "Additional DB constraints: case-insensitive unique username/email; valid role, status and "
        "portrait; is_active is true exactly when account_status is APPROVED. Public registration "
        "always creates an inactive Pending Member with a required contact email. Valid profile "
        "email edits take effect immediately; no verification fields or automatic account emails "
        "remain. Only an approved Admin changes passwords after re-authentication, confirmation "
        "and server validation; the hash, session version and audit entry save atomically. Admins "
        "contact users manually at the stored email. Maintenance targets are operator-only. Profile forms exclude "
        "role, approval and maintenance privileges. Django supplies the groups/permissions M2M "
        "tables and auth/contenttypes/admin/migration infrastructure."
    ),
    "django_session": (
        "The authenticated user ID and auth hash are in session_data; there is no user FK, "
        "session_token_hash or revoked_at column. User.session_version contributes to Django's "
        "session HMAC so revoked cookies do not revive after account reactivation. Payload encoding "
        "and signing are not application-managed file encryption."
    ),
    "vault_folder": (
        "DB: private/shared visibility check; no self-parent; case-insensitive unique root name per "
        "owner and unique sibling name per owner/parent. Services reject invalid names, cycles, "
        "mixed owner/visibility hierarchies and more than 12 parent levels. Only an empty folder "
        "with no children may change visibility. Nonempty folder deletion is blocked."
    ),
    "vault_vaultfile": (
        "DB: blob unique/nonempty; size_bytes > 0; original_name and content_type nonempty. "
        "Index: (owner_id, created_at); created_at is indexed separately. A destination must be owned "
        "or explicitly shared. Original names survive metadata edits. blob is the stored filename/path "
        "reference; bytes live in private Supabase Storage. No checksum or is_encrypted field exists."
    ),
    "workspace_chatmessage": (
        "DB: UNIQUE(sender_id, submission_id); body contains non-whitespace and is at most 4,000 "
        "characters. Index: (sender_id, created_at); ordered by id. One text-only group conversation; "
        "no recipient, file or folder FK. Chat editing/deletion and edited_at/deleted_at fields are "
        "not implemented. PROTECT retains the sender; account erasure cannot bypass this restriction."
    ),
    "workspace_activitylog": (
        "DB action choices: register, login, logout, profile, account, upload, download, preview, "
        "file_update, file_delete, folder_create, folder_update, folder_delete, chat, settings. "
        "created_at is indexed; newest id first. Actor labels support attribution; controlled "
        "account erasure may anonymize labels. Activity access is Admin-only."
    ),
    "workspace_workspacesettings": (
        "DB checks: id = 1; max_upload_mib between 1 and 50; storage_limit_mib NULL or >= 1. "
        "Validators repeat these bounds. NULL quota means no application-wide limit. Usage is the "
        "sum of current file size_bytes, separate from the provider's allocation. A locked policy "
        "row serializes quota-sensitive saves; lowering the quota below usage or submitting a stale "
        "version is rejected. The updating Admin is recorded in activity_logs, not an updated_by FK."
    ),
    "vault_favorite": (
        "DB: UNIQUE(user_id, file_id). POST save/remove is idempotent. Lists and subsequent file "
        "access use current file visibility. Deleting a file or permitted user erasure removes "
        "its dependent favorites."
    ),
    "workspace_notification": (
        "Index: (recipient_id, read_at, created_at). Lists, unread counts and read acknowledgments "
        "are recipient-scoped. Read actions use POST and CSRF. Destinations are validated internal "
        "paths. Admin registration notices and account access changes generate notifications."
    ),
    "vault_storagedeletionjob": (
        "No file FK: the metadata may already be gone. Deletion signals queue jobs inside the SQL "
        "transaction. Post-commit cleanup and startup processing retry them; "
        "process_storage_deletions --limit 100 is also available. Failed uploads attempt "
        "compensating cleanup. Errors retain a bounded exception type and retry delay."
    ),
    "workspace_ratelimitbucket": (
        "Key is a scoped keyed-HMAC digest. Counters are updated atomically under a row lock. "
        "Registration, login and Admin password forms apply request limits; chat separately enforces "
        "30 new messages per minute per sender. Retention commands support operational cleanup."
    ),
}


def feature_rows():
    return DATA["features"]


def story():
    result = [Cover(), PageBreak()]
    result += [
        p("<u>REVISION HISTORY TABLE</u>", "revision"),
        table(["Version", "Date", "Author", "Changes Made", "Status"], [
            ["0.1", "October 7, 2026", "Jumao-as, John Nimuel A.", "Initial proposed design", "Draft"],
            ["1.0", DATA["date"], "Jumao-as, John Nimuel A.",
             "Updated to the deployed system using the original SDD template. Added cover links, actual schema and future-work boundaries.",
             "Implemented / deployed"],
            [DATA["version"], DATA["date"], "Jumao-as, John Nimuel A.",
             "Replaced verification/recovery with Admin-managed passwords and contact email. Updated access rules, schema and local test evidence.",
             "Tested / awaiting release"],
        ], [50, 94, 94, 164, CONTENT - 402], header_fill=None),
        p("TABLE OF CONTENTS", "toc_title"),
        p("Contents", "toc_label"),
    ]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle(
        "TOC entry", fontName="SDD", fontSize=10.5, leading=17,
        leftIndent=0, firstLineIndent=0, spaceBefore=16, spaceAfter=12,
    )]
    toc.dotsMinLevel = 0
    result += [toc, PageBreak()]
    result += [
        heading("1.0 DESCRIPTION OF THE PROPOSED SYSTEM", "system"),
        p("1.1 Project Overview", "h2"),
        p("WeFiles is a browser-based private file-sharing and group communication platform for "
          "small organizations, student groups and communities. This revised SDD describes the "
          "implemented system and its existing deployment. The account update below awaits release. Approved Admins and Members organize files, "
          "access explicitly shared content and participate in one persistent group conversation."),
        p("Django authenticates users and checks access on protected requests. Supabase PostgreSQL "
          "stores account, folder, file metadata, chat and audit records. File bytes are stored "
          "separately in a private Supabase Storage bucket through its S3-compatible interface."),
        p("1.2 Project Information", "h2"),
        p("<b>Project Name:</b> WeFiles<br/>"
          "<b>Domain:</b> Private File Sharing and Group Communication<br/>"
          "<b>Primary Users:</b> Administrators and Regular Members<br/>"
          "<b>Target Users:</b> Small teams, communities, student groups, clubs and associations."),
        p("<b>Deployment:</b> Render web service over HTTPS; hosted Supabase PostgreSQL and private "
          "Storage. Stable deployment code comes from main. The responsive browser interface works "
          "on desktop, tablet and phone. Local setup uses native PostgreSQL and Django's development "
          "server; production uses Gunicorn and WhiteNoise."),
        p(f'<b>Implementation Baseline:</b> local application commit {DATA["baseline"]} on '
          f'{DATA["account_branch"]}, reviewed {DATA["date"]}. Admin-managed passwords and '
          'contact-email registration are tested locally and await owner-operated PRs through '
          'develop into main, migration and deployment. The public app remains on its existing '
          'main deployment; this revision does not claim hosted acceptance of the account update.'),
        p("1.3 Problem Statement", "h2"),
        p("Small groups often use separate applications for files and communication. Scattered "
          "documents and unclear permissions make records difficult to find and maintain. A central "
          "workspace needs clear account approval, ownership and sharing rules so private data is "
          "not exposed accidentally."),
        p("1.4 Proposed Solution", "h2"),
        p("The implemented solution combines registration and Admin approval with private folders, "
          "explicit shared folders, file management and one group chat. Members manage their own "
          "records and access shared content. Admins manage approvals, roles, file access, activity "
          "and workspace upload/storage limits."),
        p("Forms validate input on the server. Views scope records and mutation services recheck "
          "permissions, use Django ORM queries, lock applicable records and save related metadata "
          "atomically. Storage is external to the SQL transaction, so deletion uses a durable retry "
          "queue and failed uploads attempt compensating cleanup."),
        p("1.5 Objectives", "h2"),
        *items([
            "Provide contact-email registration, Admin approval, Admin-managed passwords, login/logout, role dashboards and own-profile management.",
            "Enforce Admin/Member permissions in views and services, including ownership and explicit sharing.",
            "Require one folder per upload and preserve original metadata while supporting search, preview, download and deletion.",
            "Validate file size, folder hierarchy and workspace quota; prevent invalid records and unsafe account changes.",
            "Provide persistent group chat with polling and history, independent of files and folders.",
            "Record important actions for Admin monitoring and offer clear success, validation and error feedback.",
            "Maintain HTTPS production settings, protected private storage and automated regression coverage.",
        ], numbered=True),
        p("1.6 Scope", "h2"),
        p("Included Features:", "h3"),
        p("User Accounts and Access Control", "h3"),
        *items([
            "Registration with a required contact email as a Pending Member; Admin approval enables sign-in.",
            "Username/email login, confirmed POST logout, Admin-only password changes and expiring revocable sessions.",
            "Own profile, display name, 30 built-in portrait choices and immediately saved, validated contact-email changes.",
            "Admin account status/role controls; guarded account erasure or deactivation when chat history is retained.",
        ]),
        p("File Storage and Organization", "h3"),
        *items([
            "Owned private folders and explicit shared folders, including nested folder creation, rename and move.",
            "Required-folder uploads, metadata editing/moving, authorized previews/downloads and confirmed deletion.",
            "Search by filename/original name/description; type, uploader, folder, access and saved filters; sorting and pagination.",
            "Saved files, filtered CSV inventory, tracked storage usage, configurable maximum upload size and optional workspace quota.",
        ]),
        p("Communication and Administration", "h3"),
        *items([
            "One shared text conversation, persistent history and three-second HTTP polling.",
            "Floating/minimizable desktop chat using the same messages and permissions; full-page chat on mobile.",
            "Role dashboards, member filters, approval controls, Admin-only activity log and typed workspace settings.",
            "Recipient-scoped notifications with POST read acknowledgments.",
        ]),
        p("Deployment and Interface", "h3"),
        *items([
            "Render HTTPS deployment from main, hosted Supabase PostgreSQL/private Storage and collected static files.",
            "Responsive interface, privacy information, light/dark themes and custom error pages.",
            "White light header, pale logo-green sidebar, neutral charcoal dark mode, collapsible navigation and an on-demand portrait chooser.",
        ]),
        p("Excluded Features:", "h3"),
        *items([
            "Public file links and sharing with people outside this WeFiles workspace.",
            "Private one-to-one chat, voice/video calls and simultaneous document editing.",
            "Multiple tenants, native mobile/desktop applications and automatic folder/cloud synchronization.",
            "Built-in antivirus scanning; upload MIME metadata is not a general MIME allowlist or malware scan.",
            "Automatic verification/recovery emails and self-service password changes. Admins communicate password changes manually using the stored contact email.",
        ]),
        KeepTogether([
        p("Future Work (not built in this version):", "h3"),
        *items([
            "File checksums/integrity verification and application-managed file encryption.",
            "PDF/Office inline previews, advanced Admin analytics beyond the CSV inventory, and chat editing/deletion.",
            "Scheduled backup/restore drills and alerting integration; these are not verified operational features.",
        ]),
        ]),
        p("1.7 Limitations", "h2"),
        *items([
            "One workspace and one group conversation; approved, active access is required. Contact email is required without email verification.",
            "Password changes require an approved Admin's current password, strong matching new passwords and explicit confirmation. Members contact their Admin; maintenance accounts and a locked-out sole Admin need operator assistance.",
            "Uploads must contain data and fit the configured 1-50 MiB maximum. Optional workspace quota counts metadata bytes; provider storage limits also apply.",
            "Folder nesting is limited to 12 parent levels. Child owner/visibility must match the parent; only empty folders without children can change sharing.",
            "Supported image previews are validated PNG/JPEG/GIF/WebP up to 10 MiB and 25 million pixels. TXT/MD/CSV/LOG/JSON previews show at most 64 KiB as escaped text; other formats use download.",
            "Chat is text-only, at most 4,000 characters and 30 new messages per minute per sender. Updates use polling; there are no WebSockets.",
            "Accounts with protected chat history cannot be erased. Admin deactivation retains sender attribution. Last-Admin and maintenance-account safeguards also apply.",
            "Provider availability, backup retention, maintenance scheduling and keeping the service online until grades are released remain the owner's responsibility. Free-tier cold starts can delay initial loading.",
        ]),
        p("<b>Production controls:</b> DJANGO_DEBUG=False; secret/database/storage credentials "
          "in hosting environment variables; .env ignored by Git. ALLOWED_HOSTS and trusted CSRF "
          "origins cover the deployment domain, with Render hostname support. HTTPS redirects, secure "
          "cookies, HSTS and CSRF apply. build.sh runs checks/collectstatic; start.sh applies migrations, "
          "processes cleanup jobs and starts Gunicorn. The database is hosted PostgreSQL, not SQLite. "
          "The app uses Django Auth with no SMTP provider or automatic account email."),
        p(f'<b>Verification:</b> This account update passed all {DATA["local_test_count"]} Django '
          f'tests in {DATA["local_test_seconds"]} s on isolated native PostgreSQL, with no skips. '
          'Coverage includes contact email, approval, migration, Admin passwords, validation, CSRF, '
          'stale forms, session revocation and rollback. All 16 theme/navigation checks pass. '
          f'<link href="{REPOSITORY}/actions/runs/47889304913" color="#0F4761">'
          'Earlier 242-test CI evidence</link> predates this branch. Run python manage.py test '
          'with isolated PostgreSQL.'),
        p("<b>Hosted evidence, December 8, 2026:</b> Public HTTPS, login/registration, health, "
          "static assets, protected redirects and custom 404 passed read-only checks. The owner "
          "confirmed main deployment, production variables, migrations, role accounts, sample data "
          "and upload/download. These checks predate the account update, which awaits release and "
          "hosted acceptance. Private settings and hosted writes were not independently inspected."),
        p("Schema and References", "h3"),
        p("Django migrations define the schema; run python manage.py migrate. Models/services: "
          "accounts/, vault/, workspace/. Configuration: config/, render.yaml, build.sh, start.sh. "
          "README.md and docs/RENDER_DEPLOYMENT.md give setup/release steps. "
          f'Current test output: {DATA["local_test_log"]}; the earlier dated log remains in '
          'scripts/report_assets/sdd/.', "small"),
        PageBreak(),
        heading("2.0 FEATURE LIST", "features"),
        p("2.1 Feature List (MoSCoW)", "h2"),
        p("MUST HAVE", "h2"),
        *items([
            "<b>User Registration and Authentication</b> - Implemented contact-email registration, approval-only sign-in, Admin password management and confirmed logout.",
            "<b>Account Approval and Role Management</b> - Implemented Admin approval/status decisions and guarded Admin/Member access.",
            "<b>Profile Management</b> - Implemented own-profile editing, portraits and immediate contact-email updates.",
            "<b>File and Folder Management</b> - Implemented upload, metadata editing/moving, download and confirmed deletion within folders.",
            "<b>Search and Filtering</b> - Implemented visibility-scoped filters, sorting, pagination, saved files and CSV inventory.",
            "<b>Group Chat</b> - Implemented one persistent polling-based conversation and desktop floating window.",
            "<b>Admin Dashboard and Activity</b> - Implemented account/file/storage totals, account controls and audit filters.",
            "<b>Session Management</b> - Implemented database session expiry and password/session-version revocation.",
        ], numbered=True),
        p("SHOULD HAVE", "h2"),
        *items([
            "<b>File Preview</b> - Implemented supported image and escaped text previews; download fallback for other formats.",
            "<b>Storage Usage Monitoring</b> - Implemented tracked metadata byte totals and optional quota, separate from provider allocation.",
            "<b>Light/Dark Theme</b> - Implemented persistent theme choices and responsive navigation.",
            "<b>System Configuration</b> - Implemented typed upload/quota settings with confirmation and stale-form protection.",
            "<b>User Activation/Deactivation</b> - Implemented Admin status changes with session revocation and last-Admin safeguards.",
        ], numbered=True),
        p("COULD HAVE", "h2"),
        *items([
            "<b>File Checksum/Integrity Verification</b> - Future work; not implemented.",
            "<b>Additional File Metadata</b> - Implemented original/display name, description, MIME, size, timestamps and private storage key.",
            "<b>Advanced Administrative Reports</b> - Future work; current reporting is limited to dashboards, activity filters and CSV inventory.",
        ], numbered=True),
        p("WON'T HAVE", "h2"),
        *items([
            "Public links, external sharing and multiple tenants.",
            "Private one-to-one messages, voice/video and collaborative document editing.",
            "Native clients and automatic desktop/mobile/cloud synchronization.",
        ], numbered=True),
        PageBreak(),
        p("2.2 Feature Descriptions", "h2"),
        p("Table aliases below map to the actual Django table names in Section 4.2. Every "
          "protected feature requires an approved active account. Stored emails support Admin contact; they are not verification gates.",
          "small"),
        table(["ID", "Feature", "Description", "User", "Tables Used"], feature_rows(),
              [35, 79, 203, 53, CONTENT - 370]),
        Spacer(1, 8),
        p("Shared access grants reading/downloading and contributing uploads. It does not grant "
          "editing or deleting another member's upload or folder. Preview, saved-file and CSV flows "
          "recheck the same visibility scope. Metadata edits preserve the original upload name.",
          "small"),
        PageBreak(),
        heading("3.0 BUSINESS RULES", "rules"),
        p("3.1 Business Rules", "h2"),
        table(["Rule ID", "Business Rule", "Related Entity", "Enforcement"],
              DATA["rules"], [43, 211, 83, CONTENT - 337]),
        Spacer(1, 9),
        p("Additional safeguards preserve at least one approved Admin, block self-deactivation "
          "and protect retained chat senders. POST forms use CSRF; delete/logout actions ask for "
          "confirmation. Standard forms redirect after a successful POST; chat uses idempotent "
          "submission UUIDs and bounded JSON updates. ORM queries and escaped templates protect "
          "user input; custom errors handle invalid IDs and production failures."),
        PageBreak(),
        heading("4.0 DATA MODELLING", "data"),
        p("4.1 Entity Relationship Diagram", "h2"),
        p("File workspace. Physical table names and selected fields are shown; the complete "
          "dictionary follows in Section 4.4.", "small"),
        ERD("vault"),
        p("Crow's foot = many; circle = zero; bar = one. Solid lines are real ForeignKeys. "
          "The folder loop is its nullable parent relation. Deletion jobs are independent of "
          "file metadata that may already be deleted.", "small"),
        PageBreak(),
        p("4.1 Entity Relationship Diagram (continued)", "h2"),
        p("Shared services. The User box repeats the same accounts_user entity. Chat has no "
          "file, folder or recipient relation.", "small"),
        ERD("workspace"),
        p("The dashed session binding is an application association, not a ForeignKey. "
          "Django stores the user ID inside encoded session_data. Settings and throttle tables "
          "have no user FK; settings updates identify the Admin through activity_logs.", "small"),
        PageBreak(),
        p("4.2 Entities", "h2"),
        table(["Entity / actual table", "Description"], [
            [entry["alias"] + " / " + entry["table"], ENTITY_DESCRIPTIONS[entry["alias"]]]
            for entry in DATA["tables"]
        ], [214, CONTENT - 214]),
        p("4.3 Relationships", "h2"),
        table(["Relationship", "Cardinality", "Description"], [
            ["users - folders", "1 : M", "Each folder has 1 owner; user has 0..many. owner_id: Django CASCADE."],
            ["users - files", "1 : M", "Each file has 1 uploader; user has 0..many. owner_id: CASCADE."],
            ["folders - folders", "0..1 : M", "Child has 0..1 parent; parent has 0..many children. parent_id: PROTECT."],
            ["folders - files", "1 : M", "Each file has 1 required folder; folder has 0..many files. folder_id: RESTRICT."],
            ["users - chat_messages", "1 : M", "Each message has 1 sender; user has 0..many. sender_id: PROTECT."],
            ["users - activity_logs", "0..1 : M", "Activity has 0..1 actor; user has 0..many events. actor_id: SET_NULL."],
            ["users/files - favorites", "1 : M each", "Each favorite has 1 user and 1 file; parents have 0..many. Both FKs CASCADE."],
            ["users - notifications", "1 : M", "Each notification has 1 recipient; user has 0..many. recipient_id: CASCADE."],
            ["users - sessions", "Payload only", "Django encodes the authenticated user ID in session_data; no user FK."],
            ["chat_messages - folders/files", "None", "One independent group conversation; no file/folder/recipient FK."],
            ["settings, rate_limits, storage_deletions", "Independent", "No user/file FK. Settings actor is audited; deletion jobs outlive file metadata."],
        ], [145, 70, CONTENT - 215]),
        Spacer(1, 6),
        p("on_delete values describe Django deletion-collector behavior. Account erasure first "
          "applies additional service rules: retain protected chat senders, prevent loss of the "
          "last Admin and preserve other users' shared uploads.", "small"),
        PageBreak(),
        p("4.4 Data Dictionary", "h2"),
        p("PostgreSQL types reflect the Django schema. NULL is explicit; blank-allowed text "
          "may store an empty string. Defaults and automatic timestamps refer to model behavior, "
          "not guaranteed SQL DEFAULT clauses. Cross-record authorization is enforced by services.",
          "small"),
    ]
    for entry in DATA["tables"]:
        result += [
            CondPageBreak(110),
            p("Table: " + entry["table"], "dict_title"),
            table(["Column Name", "Data Type", "Constraints", "Description"],
                  entry["fields"], [104, 85, 154, CONTENT - 343]),
            Spacer(1, 6),
            KeepTogether([plain(TABLE_NOTES[entry["table"]], "small")]),
            Spacer(1, 8),
        ]
    result += [
        PageBreak(),
        heading("SUBMISSION CHECKLIST", "checklist"),
        p("The checks below apply to this updated SDD. Page numbering excludes the cover, "
          "as in the supplied template.", "small"),
        table(["Done", "Item"], [
            [Checkmark(), "Cover includes course, section, project, student name, version, date and status."],
            [Checkmark(), "Deployment and GitHub repository links are visible and clickable on the cover."],
            [Checkmark(), "Revision history and automatic table of contents are updated."],
            [Checkmark(), "Section 1.0 covers the actual system, problem, solution, objectives, scope and limitations."],
            [Checkmark(), "Unbuilt features are excluded or explicitly marked as future work."],
            [Checkmark(), "All F-01-F-15 feature descriptions identify users and tables."],
            [Checkmark(), "All BR-01-BR-23 business rules have related entities and enforcement."],
            [Checkmark(), "Crow's foot diagrams show PKs, FKs and cardinality; the session payload binding is distinguished."],
            [Checkmark(), "Every diagram entity has a data dictionary; actual Django fields and deletion policies are documented."],
            [Checkmark(), "PDF filename follows SystemName-Lastname-Firstname-Section-SDD.pdf and is saved in docs/."],
        ], [40, CONTENT - 40]),
    ]
    return result


class SDDDocument(BaseDocTemplate):
    def __init__(self, destination):
        super().__init__(str(destination), pagesize=A4, leftMargin=MARGIN,
                         rightMargin=MARGIN, topMargin=TOP, bottomMargin=BOTTOM,
                         title="WeFiles - Software Design Document (SDD)",
                         author="Jumao-as, John Nimuel A.",
                         subject="G1 - as-built system using the original SDD template")
        self.addPageTemplates(PageTemplate("SDD", frames=[Frame(
            MARGIN, BOTTOM, CONTENT, HEIGHT - TOP - BOTTOM,
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        )], onPage=self.furniture))

    def furniture(self, canvas, document):
        if document.page == 1:
            return
        canvas.saveState()
        canvas.setFont("SDD", 11)
        canvas.setFillColor(INK)
        canvas.drawRightString(WIDTH - MARGIN, 17, str(document.page - 1))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if getattr(flowable, "bookmark", None):
            key = flowable.bookmark
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(), key, 0)
            if key != "checklist":
                self.notify("TOCEntry", (0, flowable.getPlainText(), self.page - 1, key))


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document = SDDDocument(OUTPUT)
    document.multiBuild(story())
    print(f"Built {OUTPUT.relative_to(ROOT)} ({document.page} pages; original SDD template)")


if __name__ == "__main__":
    build()
