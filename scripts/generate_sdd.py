"""Build the December 8, 2026 as-built SDD from the reviewed application snapshot.

Run: python -m pip install -r requirements-docs.txt
     python scripts/generate_sdd.py

This documentation builder does not load .env, connect to a database or contact
the hosted application. Keep the descriptions and evidence dates current when
revising it. The PDF has fixed section pages so its contents can be checked.
"""
from pathlib import Path
import math
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs/WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf"
DEPLOYMENT = "https://we-files.onrender.com/"
REPOSITORY = "https://github.com/siiinbad/WeFiles-Jumao-as-JohnNimuel-G1"
BASELINE = "d71aad1"
DATE = "December 8, 2026"
WIDTH, HEIGHT = A4
MARGIN = 42
CONTENT = WIDTH - 2 * MARGIN
INK = colors.HexColor("#202728")
MUTED = colors.HexColor("#526064")
GREEN = colors.HexColor("#79D447")
PALE = colors.HexColor("#F0F7EB")
RULE = colors.HexColor("#D7E0D4")

# ReportLab ships these fonts; no system fonts or extra rendering packages needed.
FONTS = Path(reportlab.__file__).parent / "fonts"
for suffix, filename in (("", "Vera.ttf"), ("-Bold", "VeraBd.ttf"),
                         ("-Italic", "VeraIt.ttf"), ("-BoldItalic", "VeraBI.ttf")):
    pdfmetrics.registerFont(TTFont("SDD" + suffix, FONTS / filename))
pdfmetrics.registerFontFamily("SDD", normal="SDD", bold="SDD-Bold",
                              italic="SDD-Italic", boldItalic="SDD-BoldItalic")

STYLES = {
    "body": ParagraphStyle("body", fontName="SDD", fontSize=10, leading=14.4,
                           textColor=INK, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="SDD", fontSize=9, leading=12.5,
                            textColor=MUTED, spaceAfter=7),
    "h1": ParagraphStyle("h1", fontName="SDD-Bold", fontSize=18, leading=23,
                         textColor=INK, spaceAfter=15, keepWithNext=True),
    "h2": ParagraphStyle("h2", fontName="SDD-Bold", fontSize=11.5, leading=15,
                         textColor=INK, spaceBefore=8, spaceAfter=7, keepWithNext=True),
    "cell": ParagraphStyle("cell", fontName="SDD", fontSize=9, leading=12.3,
                           textColor=INK, spaceAfter=0, splitLongWords=True),
    "head": ParagraphStyle("head", fontName="SDD-Bold", fontSize=9, leading=12,
                           textColor=INK, spaceAfter=0),
    "title": ParagraphStyle("title", fontName="SDD-Bold", fontSize=33, leading=40,
                            textColor=INK, spaceAfter=8),
    "subtitle": ParagraphStyle("subtitle", fontName="SDD", fontSize=17, leading=23,
                               textColor=INK, spaceAfter=10),
}


def p(text, style="body"):
    return Paragraph(text, STYLES[style])


def plain(text, style="body"):
    return p(escape(text), style)


def table(headers, rows, widths, compact=False):
    data = [[plain(str(value), "head") for value in headers]]
    data += [[plain(str(value), "cell") for value in row] for row in rows]
    result = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    padding = 5 if compact else 6
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFBFA")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, GREEN),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
    ]))
    return result


def bullets(items):
    return [p("<b>" + str(i) + ".</b> " + text) for i, text in enumerate(items, 1)]


def dictionary(title, rows, note=None):
    result = [p(title, "h2"), table(
        ["Column", "PostgreSQL type / null", "Purpose and constraints"],
        rows, [144, 112, CONTENT - 256], compact=True,
    )]
    if note:
        result.append(p(note, "small"))
    return result


class Logo(Flowable):
    """Draw the existing straight-line SVG as vectors, preserving its paths."""

    def __init__(self, width=125):
        super().__init__()
        self.width = width
        self.height = width * 580 / 825

    def draw(self):
        c = self.canv
        c.saveState()
        scale = self.width / 825
        c.translate(0, self.height)
        c.scale(scale, -scale)
        for element in ET.parse(ROOT / "static/brand/logo.svg").getroot():
            path = c.beginPath()
            tokens = re.findall(r"[MLZ]|-?\d+(?:\.\d+)?", element.attrib["d"])
            index = 0
            while index < len(tokens):
                command = tokens[index]
                index += 1
                if command == "Z":
                    path.close()
                else:
                    x, y = float(tokens[index]), float(tokens[index + 1])
                    index += 2
                    if command == "M":
                        path.moveTo(x, y)
                    else:
                        path.lineTo(x, y)
            c.setFillColor(colors.HexColor(element.attrib["fill"]))
            c.setStrokeColor(colors.black)
            c.setLineWidth(2)
            c.drawPath(path, fill=1, stroke=1)
        c.restoreState()


class ERD(Flowable):
    """Crow's foot notation for the actual tables; all edges are explicitly drawn."""

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.width, self.height = CONTENT, 565

    def node(self, x, y, w, h, title, fields):
        c = self.canv
        c.setFillColor(colors.white)
        c.setStrokeColor(RULE)
        c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
        c.setFillColor(PALE)
        c.rect(x + 0.5, y + h - 25, w - 1, 24, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont("SDD-Bold", 9.1)
        c.drawString(x + 8, y + h - 16, title)
        c.setFont("SDD", 8.6)
        for index, field in enumerate(fields):
            c.drawString(x + 8, y + h - 40 - index * 13, field)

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
            self.node(0, 310, 215, 100, "workspace_chatmessage", ["PK id; FK sender_id -> user", "body; submission_id", "sender_label; created_at"])
            self.node(295, 310, 215, 100, "workspace_notification", ["PK id (uuid)", "FK recipient_id -> user", "kind; text; destination; times"])
            self.node(0, 140, 215, 100, "workspace_activitylog", ["PK id; FK actor_id -> user (null)", "action; entity_type; entity_id", "actor_label; description; time"])
            self.node(295, 140, 215, 100, "django_session", ["PK session_key (varchar 40)", "session_data; expire_date", "User ID in payload; no user FK"])
            self.node(0, 5, 245, 85, "workspace_workspacesettings", ["PK id = 1; max_upload_mib", "storage_limit_mib (null allowed)", "version; updated_at; no user FK"])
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


PAGES = []


def page(title, items, anchor=None):
    heading = p(title, "h1")
    heading.bookmark = anchor or f"page-{len(PAGES) + 1}"
    PAGES.append([heading, *items])


# Page 1 - cover. Links are visible and clickable, rather than hidden in a footer.
PAGES.append([
    Spacer(1, 22), Logo(135), Spacer(1, 18),
    p("WeFiles", "title"), p("Software Design Document", "subtitle"),
    p("As-built system specification", "h2"), Spacer(1, 18),
    table(["Project information", "Details"], [
        ("Prepared by", "Jumao-as, John Nimuel A."),
        ("Section", "G1"),
        ("Institution", "Cebu Institute of Technology - University"),
        ("Course", "CSIT327-G1 - Information Management 2"),
        ("Version / date", f"1.0 / {DATE}"),
        ("Status", "Implemented and deployed; documentation updated"),
        ("Application baseline", f"main at {BASELINE} (PR #43); reviewed on December 8, 2026"),
    ], [140, CONTENT - 140]),
    Spacer(1, 24), p("Deployment link", "h2"),
    p(f'<link href="{DEPLOYMENT}" color="#275F34">{DEPLOYMENT}</link>'),
    p("GitHub repository link", "h2"),
    p(f'<link href="{REPOSITORY}" color="#275F34">{REPOSITORY}</link>'),
    Spacer(1, 20),
    p("Django application on Render with a hosted Supabase PostgreSQL database and private Supabase Storage. Deployment uses the main branch.", "small"),
])

# Page 2
page("Revision history and contents", [
    table(["Version / date", "Author", "Change / status"], [
        ("0.1 / October 7, 2026", "Jumao-as, John Nimuel A.", "Original proposed design; Draft."),
        ("1.0 / December 8, 2026", "Jumao-as, John Nimuel A.", "Aligned features, business rules, schema and deployment with the implemented system. Added cover links and separated future work."),
    ], [112, 142, CONTENT - 254]),
    p("Table of contents", "h2"),
    table(["Section", "Page"], [
        ("1.0 Description of the implemented system", "3"),
        ("1.6 Scope and 1.7 limitations", "4"),
        ("2.0 Feature list and priorities", "5-7"),
        ("3.0 Business rules", "8-9"),
        ("4.0 Data modelling / 4.1 entity relationship diagrams", "10-11"),
        ("4.2 Entities and 4.3 relationships", "12"),
        ("4.4 Data dictionary", "13-17"),
        ("5.0 Architecture, access and interface design", "18"),
        ("6.0 Production deployment", "19"),
        ("7.0 Verification and future work", "20"),
        ("8.0 References and document validation", "21"),
    ], [CONTENT - 65, 65]),
    p("How to read this revision", "h2"),
    p("Sections 1.0-4.4 retain the original SDD's main structure and F-01-F-15 / BR-01-BR-22 identifiers. Table names, columns and rules now describe the Django implementation. Sections 5.0-8.0 document its architecture, deployment and evidence."),
    p("The baseline identifies application code, not a guarantee that a hosting dashboard cannot change later. Public observations, committed test results and owner-confirmed hosted checks are distinguished in Section 7.0.", "small"),
])

# Page 3
page("1.0 Description of the implemented system", [
    p("1.1 Project overview", "h2"),
    p("WeFiles is a browser-based private file workspace and group conversation for a single small organization, class or community. Approved Admins and Members organize files into folders, search and download accessible content, and participate in one persistent group chat."),
    p("Account, folder, file metadata, messages and audit records are stored in Supabase PostgreSQL. Uploaded file bytes are stored separately in a private Supabase Storage bucket through its S3-compatible interface. Django authenticates users and authorizes every protected request."),
    p("1.2 Project information", "h2"),
    table(["Item", "Implemented design"], [
        ("Domain", "Private file sharing and group communication"),
        ("Primary users", "Admin and Member within one workspace"),
        ("Clients", "Responsive web browser on desktop, tablet or phone"),
        ("Application", "Python / Django templates, CSS and JavaScript"),
        ("Hosting", "Render web service; hosted Supabase PostgreSQL and private Storage"),
    ], [112, CONTENT - 112]),
    p("1.3 Problem statement", "h2"),
    p("Small groups need an organized place for files and communication with clear approval, ownership and shared access rules. Scattered documents, unclear permissions and uncontrolled account access make records difficult to find and maintain."),
    p("1.4 Implemented solution", "h2"),
    p("A central authenticated workspace combines account approval, private and explicitly shared folders, file management and a shared conversation. Administrators review members, inspect usage and activity, and configure upload and storage limits."),
    p("1.5 Objectives", "h2"),
    *bullets([
        "Provide registration, email verification, login, role dashboards and profile management.",
        "Keep private records scoped to their owners and expose only explicitly shared content to approved members.",
        "Require a folder for every upload, preserve metadata and enforce size, quota and deletion rules.",
        "Support persistent group communication and trace important actions through an Admin-only audit log.",
        "Run with production security settings and automated regression coverage.",
    ]),
])

# Page 4
page("1.6 Scope and 1.7 limitations", [
    p("Included in the deployed application", "h2"),
    table(["Area", "Scope"], [
        ("Accounts", "Registration; verification/resend; Admin approval; username/email login; confirmed logout; password reset/change; own profile, portrait and controlled account erasure."),
        ("Access", "Admin/Member dashboards and view/service authorization. Existing content defaults to private; explicit shared folders allow approved users to read/download and contribute uploads."),
        ("Files and folders", "Nested folders; upload; metadata rename/description/move; authenticated preview/download; confirmed deletion; search/filter/sort; saved files; CSV inventory."),
        ("Communication", "One persistent group conversation, history pages and three-second HTTP polling. Desktop floating chat uses the same messages and permissions."),
        ("Administration", "Member approval/status/role controls, activity filters, storage totals, maximum upload size and optional workspace quota."),
        ("Supporting interface", "Notifications, privacy page, responsive navigation, collapsible desktop sidebar, light/dark themes, hidden-until-open portrait chooser and custom error pages."),
    ], [110, CONTENT - 110]),
    p("Current limits", "h2"),
    *bullets([
        "One workspace and one group conversation; no tenant separation or private direct messaging.",
        "Uploads must contain data and fit the configured 1-50 MiB maximum. Overall storage quota is optional and counts file metadata bytes; provider limits also apply.",
        "Folder depth is limited to 12 parent levels. Sharing can change only on an empty folder, with no child folders. A child shares its parent's owner and visibility.",
        "Image previews support validated PNG/JPEG/GIF/WebP up to 10 MiB and 25 million pixels. Text previews display at most 64 KiB of TXT/MD/CSV/LOG/JSON; other formats use download.",
        "Chat is text-only, up to 4,000 characters and 30 new messages per minute per sender. Polling provides periodic updates; WebSockets are not implemented.",
        "Account erasure is blocked when a protected chat sender must be retained. Admin deactivation is the supported alternative in that case.",
    ]),
    p("Excluded features are listed explicitly in Section 7.3. Provider availability, backup schedules and account maintenance remain operational responsibilities.", "small"),
])

# Page 5
page("2.0 Feature list", [
    p("2.1 MoSCoW priorities and implementation status", "h2"),
    table(["Priority", "As-built status"], [
        ("Must Have", "F-01-F-07 and F-09-F-15 implemented: accounts, access, core file/folder flows, search, chat, administration, activity, sessions and settings."),
        ("Should Have", "F-08 supported previews; storage limits, theme preferences, profile settings and account activation implemented within the stated limits."),
        ("Could Have", "Editable filename/description and saved-file/CSV support implemented. Checksums and advanced administrative reporting remain future work."),
        ("Won't Have in this version", "Public links, cross-workspace sharing, direct messages, voice/video, collaborative editing, native/sync clients and multiple tenants."),
    ], [105, CONTENT - 105]),
    p("2.2 Feature descriptions - accounts", "h2"),
    table(["ID / feature", "Behavior and authorized users", "Tables used"], [
        ("F-01 Authentication", "Public registration creates a Pending Member and requests email verification. Username/email login requires approved active access and applicable verification. Password recovery/change and confirmed POST logout are supported.", "accounts_user; django_session; workspace_ratelimitbucket; workspace_activitylog"),
        ("F-02 Account approval", "Admin approves, rejects, deactivates or reactivates accounts. Approval and email verification are independent prerequisites for new public registrations.", "accounts_user; workspace_notification; workspace_activitylog"),
        ("F-03 Role management", "Admin and Member are checked on the server. Members cannot alter privilege fields. Self-deactivation and loss of the last approved Admin are blocked; allowed role changes revoke old sessions.", "accounts_user; django_session (payload/auth hash); workspace_activitylog"),
        ("F-04 User profile", "Users edit allowlisted own profile fields, choose from 30 built-in portraits and request a verified email change. Current email stays active until confirmation. Privileged fields are excluded.", "accounts_user; workspace_activitylog; workspace_ratelimitbucket"),
    ], [100, 255, CONTENT - 355]),
])

# Page 6
page("2.2 Feature descriptions - file workspace", [
    table(["ID / feature", "Behavior and authorized users", "Tables used"], [
        ("F-05 File upload", "An approved user uploads into an owned or shared folder. Server validation checks name, positive size, configured maximum and workspace quota. The uploader is fixed; an opaque unique blob key is generated.", "accounts_user; vault_folder; vault_vaultfile; workspace_workspacesettings; workspace_activitylog; vault_storagedeletionjob (failed cleanup)"),
        ("F-06 File download", "Uploader or Admin can access private content. Approved users can access explicitly shared content. Django streams the authorized private object; it does not generate a public storage URL.", "vault_vaultfile; vault_folder; accounts_user; workspace_activitylog"),
        ("F-07 File deletion", "Uploader or Admin confirms a CSRF-protected POST. SQL deletion and a durable private-object cleanup job are recorded together. Retry handles storage failures.", "vault_vaultfile; vault_favorite; vault_storagedeletionjob; workspace_activitylog"),
        ("F-08 File preview", "Authorized text is escaped and bounded; supported images are validated by content and size. Unsupported formats remain downloadable. Preview uses the download visibility rules.", "vault_vaultfile; vault_folder; workspace_activitylog"),
        ("F-09 Folder management", "Owner or Admin creates, renames and moves nested folders; validation prevents cycles and excessive depth. Nonempty folders cannot be deleted. Existing folders remain private; shared readers cannot manage another owner's folder.", "vault_folder; vault_vaultfile; accounts_user; workspace_activitylog"),
        ("F-10 Search and filters", "Visibility-scoped search covers filename, original name and description. Type/uploader/access/folder/saved filters, sorting, file/folder pagination, saved files and a filtered CSV inventory are available.", "vault_vaultfile; vault_folder; vault_favorite; accounts_user"),
    ], [100, 255, CONTENT - 355]),
    Spacer(1, 10),
    p("File edits preserve the original uploaded name. Moving another user's upload as Admin still uses the uploader's allowed destination scope. CSV output escapes spreadsheet formula prefixes and never widens access.", "small"),
])

# Page 7
page("2.2 Feature descriptions - shared services", [
    table(["ID / feature", "Behavior and authorized users", "Tables used"], [
        ("F-11 Group chat", "Approved users send plain text to one shared conversation, with earlier history and three-second polling. Sender/submission UUID prevents duplicate sends. Desktop floating chat shares the same service; mobile uses the full page.", "workspace_chatmessage; accounts_user; workspace_activitylog"),
        ("F-12 Admin dashboard", "Admins inspect account/approval counts, file totals, tracked storage/quota and recent activity. The Member dashboard presents the user's allowed workspace information and recent conversation preview.", "accounts_user; vault_vaultfile; vault_folder; workspace_workspacesettings; workspace_activitylog; workspace_chatmessage"),
        ("F-13 Activity logging", "Account, file, folder, chat and configuration actions retain actor attribution and timestamps. The searchable/filterable paginated activity view is Admin-only.", "workspace_activitylog; accounts_user"),
        ("F-14 Session management", "Django database sessions carry the authenticated user reference and expiring session data. Password/session-version HMAC validation invalidates revoked sessions, including after later reactivation.", "django_session; accounts_user"),
        ("F-15 System configuration", "Admin confirms validated changes to the maximum upload size and optional total workspace quota. A version detects stale forms and a locked singleton coordinates quota-sensitive uploads.", "workspace_workspacesettings; accounts_user; workspace_activitylog; vault_vaultfile (usage)"),
    ], [100, 255, CONTENT - 355]),
    p("Supporting features already implemented", "h2"),
    p("Recipient-scoped notifications identify new registrations for Admins and account access changes for affected users. Read acknowledgments are POST-only. Saved files are private to the saving account; access is rechecked when listing or opening them."),
    p("The light interface uses a white header and pale logo-green sidebar; dark mode uses neutral charcoal. Theme preferences and sidebar collapse persist in browser storage. Logout asks for confirmation. Portrait choices appear only when the user opens the chooser."),
    p("Framework authentication tables and the throttle/cleanup tables also support several features; their schemas appear in Section 4.4. Built-in Django permissions are separate from the app's Admin/Member role field.", "small"),
])

# Page 8
RULES_A = [
    ("BR-01", "Usernames and email addresses must be unique, case-insensitively.", "Form validation; unique fields plus Lower(username)/Lower(email) DB constraints."),
    ("BR-02", "Application roles are Admin and Member, stored as admin and member.", "User choices and accounts_role_valid DB check; view/service role checks."),
    ("BR-03", "Public registration creates a PENDING, inactive Member; approval cannot be self-assigned.", "Registration allowlist/defaults; status/is_active DB consistency check."),
    ("BR-04", "Only an authorized Admin may approve, reject, activate, deactivate or change another user's role.", "Admin view and locked service authorization; changes audited and sessions revoked."),
    ("BR-05", "Protected content requires APPROVED and active access; new public accounts must also verify email.", "Authentication, approval/verification middleware/decorators and mutation rechecks."),
    ("BR-06", "Members cannot submit their own role or approval status through profile editing.", "Allowlisted profile fields; privileged account service is Admin-only."),
    ("BR-07", "Every uploaded file has exactly one uploader.", "Non-null owner_id FK to accounts_user; service assigns the authenticated actor."),
    ("BR-08", "Every file belongs to exactly one folder; nonempty folders cannot be removed.", "Non-null folder_id FK with Django RESTRICT; upload destination and deletion checks."),
    ("BR-09", "Members manage/delete only their uploads; Admins may manage any. Shared readers have no edit/delete grant.", "Owner/Admin service checks and scoped object lookup; confirmed CSRF-protected POST."),
    ("BR-10", "Each upload records original/display name, unique storage key, MIME metadata and size.", "Validated fields; blob stores the generated filename/location; DB key uniqueness/nonempty checks."),
    ("BR-11", "Size must be positive and within the maximum upload and optional workspace quota.", "DB size_bytes > 0; server limits; settings row lock serializes quota-sensitive saves."),
]
page("3.0 Business rules", [
    p("3.1 Original rules aligned with the implementation", "h2"),
    table(["Rule", "Testable rule", "Enforcement"], RULES_A, [48, 235, CONTENT - 283]),
    Spacer(1, 8),
    p("Database constraints protect stored invariants. Cross-record permissions, folder hierarchy and quota policy also require validated application services; saving an arbitrary model instance is not an authorized user workflow.", "small"),
])

# Page 9
RULES_B = [
    ("BR-12", "A folder has zero or more files/children and zero or one parent.", "Nullable self parent_id; required file.folder_id; FK relationships."),
    ("BR-13", "Folders cannot parent themselves, form a cycle or exceed 12 parent levels.", "DB not-self constraint; ancestry/subtree validation, same owner and visibility."),
    ("BR-14", "Only approved, active and applicable email-verified users may send group messages.", "Login/role view guard; locked fresh account/session-version check in chat service."),
    ("BR-15", "Each message has one retained sender, nonblank text and at most 4,000 characters.", "Non-null sender FK with PROTECT; form and DB body checks; sender/submission UUID uniqueness."),
    ("BR-16", "All messages form one group conversation, independent of folders/files; no direct messages.", "No folder, file, conversation or recipient FK on ChatMessage."),
    ("BR-17", "Important account, file, folder, chat and Admin actions are logged.", "Structured activity service within applicable SQL mutation transactions."),
    ("BR-18", "Activities reference their authenticated actor where applicable.", "Nullable actor_id FK with SET_NULL plus actor_label snapshot; controlled erasure scrubs attribution."),
    ("BR-19", "Only Admins may update upload/quota configuration.", "Guarded view/service, explicit confirmation, validation, atomic save and version check."),
    ("BR-20", "Every authenticated session has a unique key and an expiration time.", "Django session_key primary key and expire_date; middleware-managed session payload."),
    ("BR-21", "Expired/revoked sessions cannot access protected resources.", "Django auth/session middleware; session_version in auth HMAC; approval checks."),
    ("BR-22", "Anonymous requests cannot access file detail, previews or downloads.", "Login and visibility checks; private S3 bucket; no public blob URL."),
]
page("3.1 Business rules, continued", [
    table(["Rule", "Testable rule", "Enforcement"], RULES_B, [48, 235, CONTENT - 283]),
    p("3.2 Additional implemented safeguards", "h2"),
    p("Keep at least one approved Admin; block self-deactivation and protected chat-sender erasure. Enforce unique per-owner sibling/root folder names, empty-folder sharing changes, recipient-only notification updates and unique saved-file pairs. Mutations validate CSRF and server permissions; logout requires confirm=yes. Chat submissions are idempotent and rate limited."),
])

# Page 10
page("4.0 Data modelling", [
    p("4.1 Entity relationship diagram - file workspace", "h2"),
    p("Physical Django table names; selected PK/FK fields shown. Complete columns are in Section 4.4. The parent loop is the optional folder hierarchy.", "small"),
    ERD("vault"),
    p("Crow's foot = many; circle = zero; bar = one. Read each end as the possible count at that table. Solid lines are real FKs. The cleanup queue stores an object key after file metadata may be gone.", "small"),
])

# Page 11
page("4.1 Entity relationship diagram - services", [
    p("The User box repeats the same accounts_user entity. Chat has no file/folder/recipient relationship. Independent policy and throttle tables are shown without invented links.", "small"),
    ERD("workspace"),
    p("Dashed session binding is an application association, not a database FK or crow's foot relationship. Django stores the user identifier in encoded session_data. Activity.actor may be NULL; sender and recipient are required.", "small"),
])

# Page 12
page("4.2 Entities and 4.3 relationships", [
    table(["Entity / actual table", "Purpose"], [
        ("User / accounts_user", "Django account with application role, approval, verification and profile fields."),
        ("Folder / vault_folder", "Owned private/shared folders with an optional parent."),
        ("VaultFile / vault_vaultfile", "Metadata and private object key; exactly one folder/uploader."),
        ("Favorite / vault_favorite", "A user's saved file; unique user/file pair."),
        ("StorageDeletionJob / vault_storagedeletionjob", "Durable retry queue for private object deletion."),
        ("ChatMessage / workspace_chatmessage", "Persistent shared conversation, protected sender attribution."),
        ("ActivityLog / workspace_activitylog", "Action/actor audit records with optional actor FK."),
        ("WorkspaceSettings / workspace_workspacesettings", "One typed upload/quota policy row, id = 1."),
        ("Notification / workspace_notification", "Recipient-scoped event notifications and read status."),
        ("RateLimitBucket / workspace_ratelimitbucket", "HMAC-keyed persistent request throttle counters."),
        ("Session / django_session", "Framework session payload and expiration."),
    ], [240, CONTENT - 240], compact=True),
    p("ForeignKey cardinality and on_delete", "h2"),
    table(["ForeignKey (child -> parent)", "Cardinality / Django behavior"], [
        ("Folder.owner -> User; VaultFile.owner -> User", "Each child has 1 user; user has 0..many. CASCADE."),
        ("Folder.parent -> Folder", "Child has 0..1 parent; parent has 0..many children. PROTECT."),
        ("VaultFile.folder -> Folder", "File has 1 folder; folder has 0..many files. RESTRICT."),
        ("Favorite.user -> User; Favorite.file -> VaultFile", "Favorite has 1 of each; each parent has 0..many. CASCADE."),
        ("ChatMessage.sender -> User", "Message has 1 sender; user has 0..many. PROTECT."),
        ("ActivityLog.actor -> User", "Activity has 0..1 actor; user has 0..many. SET_NULL."),
        ("Notification.recipient -> User", "Notification has 1 recipient; user has 0..many. CASCADE."),
    ], [240, CONTENT - 240], compact=True),
    p("These are Django deletion-collector policies. Account erasure also applies service rules before deletion, including protected chat retention and preservation of other users' shared uploads. Session user binding is not a ForeignKey. Settings updates identify the Admin in ActivityLog, with no updated_by column.", "small"),
])

# Page 13
page("4.4 Data dictionary - accounts", [
    p("Types describe PostgreSQL as represented by Django. NOT NULL is the default unless NULL is stated. Blank strings are allowed only where noted; defaults and auto timestamps below are application/model behavior, not a claim of permanent SQL DEFAULT clauses.", "small"),
    *dictionary("accounts_user", [
        ("id", "bigint / NOT NULL", "PK; BigAutoField."),
        ("username", "varchar(150)", "Unique login name; additional case-insensitive uniqueness."),
        ("email", "varchar(254)", "Unique email; additional case-insensitive uniqueness."),
        ("password", "varchar(128)", "Django encoded password hash; never plaintext."),
        ("first_name, last_name", "varchar(150) each", "Blank allowed; inherited Django name fields."),
        ("display_name", "varchar(80)", "Blank allowed; preferred display name."),
        ("role", "varchar(10)", "admin/member; default member; DB choice check."),
        ("account_status", "varchar(10)", "PENDING/APPROVED/REJECTED/INACTIVE; default PENDING; DB check."),
        ("is_active", "boolean", "Default false; DB check requires true exactly when APPROVED."),
        ("is_staff, is_superuser", "boolean each", "Django maintenance privileges; operator-managed; defaults false."),
        ("last_login", "timestamptz / NULL", "Framework login timestamp."),
        ("date_joined", "timestamptz", "Inherited account creation time; default now."),
        ("session_version", "integer", "Nonnegative; default 0; revocation input to session auth hash."),
        ("email_verification_required", "boolean", "Default false for trusted legacy accounts; public registration sets true."),
        ("email_verified_at", "timestamptz / NULL", "Successful verification time."),
        ("pending_email", "varchar(254)", "Blank allowed; proposed email awaiting confirmation."),
        ("avatar_icon", "varchar(32)", "One of 30 portrait keys; randomized model default; DB choice check."),
    ]),
    p("Additional DB rules: accounts_username_ci_unique, accounts_email_ci_unique, accounts_role_valid, accounts_status_valid, accounts_status_matches_active and accounts_avatar_valid. Profile forms exclude role/status/staff/superuser fields.", "small"),
    p("Django creates accounts_user_groups and accounts_user_user_permissions plus auth/contenttypes/admin/migration infrastructure. These are framework tables, not additional application role models. There is no custom full_name, password_hash or uploaded profile_image column.", "small"),
])

# Page 14
page("4.4 Data dictionary - folders and files", [
    *dictionary("vault_folder", [
        ("id", "uuid", "PK; generated UUID4."),
        ("owner_id", "bigint", "FK accounts_user; CASCADE; owner assigned by service."),
        ("parent_id", "uuid / NULL", "FK vault_folder; PROTECT; NULL for root."),
        ("name", "varchar(80)", "Trimmed; nonblank; no slashes, control characters, '.' or '..'."),
        ("visibility", "varchar(7)", "private/shared; default private; DB choice check."),
        ("created_at, updated_at", "timestamptz each", "Automatic creation/update timestamps."),
    ], "Case-insensitive root and sibling names are unique per owner. DB blocks self-parenting; application validates owner/visibility, cycles and depth."),
    *dictionary("vault_vaultfile", [
        ("id", "uuid", "PK; generated UUID4."),
        ("owner_id", "bigint", "FK accounts_user; CASCADE; original uploader."),
        ("folder_id", "uuid", "Required FK vault_folder; RESTRICT."),
        ("blob", "varchar(100)", "Unique nonempty private key, objects/{random UUID hex}; FileField."),
        ("name", "varchar(255)", "Validated editable display filename."),
        ("original_name", "varchar(255)", "Nonempty original uploaded name; not changed by metadata edits."),
        ("description", "varchar(1000)", "Blank allowed; searchable metadata."),
        ("size_bytes", "bigint", "Strictly positive; DB check plus server maximum/quota."),
        ("content_type", "varchar(150)", "Nonempty MIME metadata; default application/octet-stream."),
        ("created_at, updated_at", "timestamptz each", "Automatic timestamps; created_at indexed."),
    ], "Index: (owner_id, created_at). File bytes are stored in Supabase Storage, not a PostgreSQL blob. blob combines the original design's generated stored-name/path concept. There are no checksum or is_encrypted columns."),
])

# Page 15
page("4.4 Data dictionary - chat and activity", [
    *dictionary("workspace_chatmessage", [
        ("id", "bigint", "PK; BigAutoField."),
        ("sender_id", "bigint", "Required FK accounts_user; PROTECT."),
        ("sender_label", "varchar(150)", "Sender display snapshot set by the service."),
        ("body", "text", "Contains non-whitespace; <=4,000 characters; form and DB check."),
        ("submission_id", "uuid", "UUID4; unique with sender_id for duplicate-send protection."),
        ("created_at", "timestamptz", "Automatic creation time; default order by id."),
    ], "Index: (sender_id, created_at). No recipient, file, folder, edited_at or deleted_at fields; editing and deleting chat messages are not implemented."),
    *dictionary("workspace_activitylog", [
        ("id", "bigint", "PK; BigAutoField."),
        ("actor_id", "bigint / NULL", "FK accounts_user; SET_NULL."),
        ("actor_label", "varchar(150)", "Actor label snapshot; controlled erasure may anonymize it."),
        ("action", "varchar(24)", "15 allowed action values; model choices and DB check."),
        ("entity_type", "varchar(30)", "Affected entity category."),
        ("entity_id", "varchar(64)", "Blank allowed; supports UUID or numeric identifiers."),
        ("description", "varchar(500)", "Blank allowed; bounded event detail."),
        ("created_at", "timestamptz", "Automatic and indexed; order newest id first."),
    ], "Actions: register, login, logout, profile, account, upload, download, preview, file_update, file_delete, folder_create, folder_update, folder_delete, chat, settings."),
    *dictionary("vault_favorite", [
        ("id", "bigint", "PK; BigAutoField."),
        ("user_id, file_id", "bigint; uuid", "Required FKs to User/File; both CASCADE; pair unique."),
        ("created_at", "timestamptz", "Automatic saved-file creation time."),
    ]),
])

# Page 16
page("4.4 Data dictionary - policy and notifications", [
    *dictionary("workspace_workspacesettings", [
        ("id", "smallint", "PK; model default 1; DB check forces singleton id = 1."),
        ("max_upload_mib", "integer", "Default 50; validator and DB check enforce 1-50 MiB."),
        ("storage_limit_mib", "integer / NULL", "NULL means no application-wide quota; otherwise >=1 MiB."),
        ("version", "integer", "Nonnegative; default 0; incremented on changes; stale-form guard."),
        ("updated_at", "timestamptz", "Automatic last update timestamp."),
    ], "Typed singleton rather than generic key/value settings. The policy row is locked during quota-sensitive changes/uploads. The updating Admin is recorded in the audit log."),
    *dictionary("workspace_notification", [
        ("id", "uuid", "PK; generated UUID4."),
        ("recipient_id", "bigint", "Required FK accounts_user; CASCADE."),
        ("kind", "varchar(30)", "Notification category."),
        ("text", "varchar(255)", "User-visible notification text; escaped on output."),
        ("destination", "varchar(255)", "Blank allowed; application validates an internal destination."),
        ("read_at", "timestamptz / NULL", "NULL until the recipient acknowledges it."),
        ("created_at", "timestamptz", "Automatic creation time."),
    ], "Index: (recipient_id, read_at, created_at). Lists, unread counts and POST read actions are scoped to the authenticated recipient."),
    p("Policy behavior", "h2"),
    p("Storage totals use the sum of current VaultFile.size_bytes. Lowering a quota below current usage is rejected. This limit is a workspace rule, separate from the Supabase project's actual storage allocation, remaining free quota, backup retention or billing."),
    p("Browser preferences", "h2"),
    p("Theme and sidebar preferences use browser storage, rather than extra SQL columns. Floating-chat open state uses sessionStorage keyed to the current user. Draft text is held only on the current page; it is not a server-side draft record."),
])

# Page 17
page("4.4 Data dictionary - operational tables", [
    *dictionary("vault_storagedeletionjob", [
        ("id", "bigint", "PK; BigAutoField."),
        ("storage_key", "varchar(100)", "Unique private object key; no FK to deleted file metadata."),
        ("attempts", "integer", "Nonnegative; default 0; increases after storage failure."),
        ("next_attempt_at", "timestamptz", "Indexed; default now; bounded exponential retry delay."),
        ("last_error_code", "varchar(80)", "Blank allowed; exception type only, not credentials."),
        ("created_at", "timestamptz", "Automatic job creation time."),
    ], "Deletion signals queue work in the SQL transaction. Post-commit cleanup, startup processing and the management command retry remaining jobs."),
    *dictionary("workspace_ratelimitbucket", [
        ("key", "varchar(64)", "PK; keyed HMAC digest of scoped request identity."),
        ("started_at", "timestamptz", "Beginning of the current throttle window."),
        ("count", "integer", "Nonnegative; default 0; atomically updated under a row lock."),
    ], "Used by account/recovery/verification rate limits. It does not store plaintext passwords, tokens or raw identity strings. Chat also enforces its own per-sender message rate."),
    *dictionary("django_session (Django framework)", [
        ("session_key", "varchar(40)", "PK; unique session identifier."),
        ("session_data", "text", "Encoded/signed session payload with user ID and auth hash."),
        ("expire_date", "timestamptz", "Indexed expiration timestamp."),
    ], "User association is in the payload, not a user_id FK. Revocation uses User.session_version and the Django auth HMAC, not custom session_token_hash/revoked_at columns. Encoded session data is not application-level file encryption."),
    p("Schema changes use committed Django migrations and python manage.py migrate. UUIDs remain UUIDs; no manually imported replacement SQL schema is required.", "small"),
])

# Page 18
page("5.0 Architecture, access and interface design", [
    p("5.1 Request and storage architecture", "h2"),
    p("Browser HTTPS requests reach Render's TLS/proxy layer and Gunicorn's Django WSGI application. Middleware enforces sessions, approval and production protections. Views validate forms and scope objects; mutation services recheck access, lock applicable rows and use the ORM. PostgreSQL stores relational records; a private S3 storage backend stores uploaded bytes. WhiteNoise serves collected static assets."),
    p("Django database transactions cover multi-step metadata, audit and cleanup-queue changes. Object storage is external to that transaction: failed uploads attempt compensating cleanup; committed deletions leave a durable retry job if object removal fails."),
    p("5.2 Access matrix", "h2"),
    table(["Action", "Public / unapproved", "Approved Member", "Approved Admin"], [
        ("Register/login/recover", "Public forms", "Own account", "Own account"),
        ("Private files/folders", "No access", "Own only", "All"),
        ("Shared files: read/download", "No access", "Yes", "Yes"),
        ("Upload to shared folder", "No access", "Yes; retains uploader", "Yes"),
        ("Edit/delete shared item", "No access", "Own upload/folder only", "All; deletion rules apply"),
        ("Group chat", "No access", "Read/send", "Read/send"),
        ("Profile/saved/notifications", "No protected access", "Own only", "Own only"),
        ("Accounts/activity/settings", "No access", "No access", "Yes; guarded rules"),
    ], [148, 120, 124, CONTENT - 392], compact=True),
    p("5.3 Validation, security and feedback", "h2"),
    p("Server-side forms/services validate input, business rules and current permissions. CSRF protects POST forms; state changes never occur on GET. Delete and logout actions require confirmation. Successful standard forms redirect after POST; chat and read acknowledgments use bounded JSON responses. ORM queries and escaped templates avoid user-built SQL or trusted user HTML. Invalid IDs resolve to controlled errors; custom 400, 403/CSRF, 404, 429 and 500 pages hide tracebacks in production."),
    p("5.4 Interface behavior", "h2"),
    p("Responsive templates retain the green/yellow logo, white light header and charcoal dark palette. Desktop navigation collapses; mobile navigation opens as a drawer. Keyboard/focus behavior, form errors, success messages and no-JavaScript fallbacks support the main flows. Desktop chat can float or minimize; users open portrait choices only when needed."),
])

# Page 19
page("6.0 Production deployment", [
    table(["Component", "Configuration / responsibility"], [
        ("Public service", "https://we-files.onrender.com/ on Render; deployment branch main. Public pages require no Render account."),
        ("Runtime", "Python 3.14.10 (.python-version); Django 5.2.19; Gunicorn. requirements.txt pins runtime dependencies."),
        ("Hosted database", "Supabase PostgreSQL via DATABASE_URL with SSL for a remote connection. No SQLite or laptop database in production."),
        ("File storage", "PRIVATE_STORAGE_BACKEND=supabase and server-only S3 endpoint/region/bucket/access-key/secret-key variables. Private bucket; Django access checks."),
        ("Environment", "DJANGO_DEBUG=False; SECRET_KEY random and at least 50 characters; database/storage/email credentials supplied as hosting environment variables. .env is ignored by Git."),
        ("Host / CSRF", "ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS cover the deployment domain; settings also derive the Render external hostname. HTTPS origin includes scheme."),
        ("Static files", "build.sh installs requirements, checks production settings and runs collectstatic. WhiteNoise uses a compressed manifest backend."),
        ("Start command", "start.sh applies migrations, runs process_storage_deletions --limit 100, then execs Gunicorn on Render's PORT with two workers and a 120-second timeout."),
        ("HTTPS / cookies", "Trusted proxy setting, secure cookies, HTTP-only session cookie, SameSite Lax, HTTPS redirect, one-year HSTS, nosniff and DENY framing in production."),
        ("Email", "Server-side Django SMTP configuration supplies verification and recovery delivery. Actual email/provider credentials stay outside this document."),
    ], [110, CONTENT - 110], compact=True),
    p("6.1 Release workflow", "h2"),
    p("Separate feature/fix/test/documentation commits live on work branches. Work PRs merge into develop; the release PR merges develop into main. main supplies stable deployment code. render.yaml disables automatic deployment triggering; the owner controls deployment and confirms successful migration/startup logs."),
    p("6.2 Operations", "h2"),
    p("Public /health/live/ checks liveness; /health/ and /health/ready/ check readiness. Cleanup/history commands support maintenance, but a recurring schedule, alerts and backup/restore drills are not established by this SDD. The owner must keep Render/Supabase services active until grades are released, monitor failures, retain backups and test recovery. Free-tier cold starts and provider limits can affect availability."),
])

# Page 20
page("7.0 Verification and future work", [
    p("7.1 Evidence and its limits", "h2"),
    table(["Evidence", "Observed / confirmed result"], [
        ("Committed local test log", "242 Django tests passed, no skips, in 12.158 s. docs/compact-avatar/django-tests.txt. Coverage includes valid/invalid input, login/role/ownership, constraints, concurrency, storage failure and standard accounts."),
        ("GitHub CI, Dec 8", "Run 47889304913 passed 242 tests in 6.903 s; system checks, migration drift and static collection passed. Tested develop b3c4ff2 has the same application tree as main d71aad1 (PR #43). No local database test rerun is claimed for this documentation update."),
        ("Public hosted checks, Dec 8", "HTTPS home/login/register and health endpoints returned 200; HTTP redirected to HTTPS. Protected endpoints redirected to login; invalid URL showed a branded 404, without a debug traceback. Production static assets loaded; response identified Gunicorn."),
        ("Owner confirmation, Dec 8", "Render deploys main with debug false and secret/database environment variables; latest migrations succeeded. Admin/Member demo accounts and sample data are ready. Hosted verification emails and upload/download work."),
        ("Boundary", "Private dashboards, environment values and authenticated hosted writes were not independently inspected in the public audit. Hosted accounts/data were left unchanged."),
    ], [130, CONTENT - 130], compact=True),
    p("7.2 Repeatable acceptance checks", "h2"),
    p("Run <b>python manage.py test</b> against an isolated local PostgreSQL test database using the README setup. Check registration/verification/approval, role dashboards, profile, private/shared ownership, upload/preview/download/delete, chat, notifications and Admin quota controls. On the deployed site verify the same flows with one working account per role, then test an invalid URL and static assets. Do not run destructive tests against the production database."),
    p("7.3 Features not implemented", "h2"),
    p("<b>Future work:</b> file checksums/integrity verification; application-managed file encryption; PDF/Office inline previews; advanced reporting beyond the CSV inventory; chat editing/deletion; automated backup/restore drills and alerting integration. No checksum, is_encrypted, edited_at or deleted_at column is claimed in the present schema."),
    p("<b>Outside current scope:</b> public sharing links, external/cross-instance sharing, private direct messages, voice/video, collaborative editing, multiple tenants, native desktop/mobile clients, automatic cloud sync and antivirus scanning. MIME metadata is recorded; the app does not claim a general upload MIME allowlist or malware detection."),
])

# Page 21
page("8.0 References and document validation", [
    p("8.1 Source of truth", "h2"),
    p(f"This revision describes application source on main at <b>{BASELINE}</b>, merged through PR #43, and the implementation inherited from develop. The SDD update itself is a separate documentation branch and commit. It changes no application behavior."),
    p("The original reference was Jumao-as-John_Nimuel-SDD 1.pdf, version 0.1, October 7, 2026 (14 PDF pages). Its proposed schema was replaced with actual Django fields and relationships; the original design is retained as the revision-history baseline."),
    table(["Reference", "Purpose"], [
        ("accounts/models.py; vault/models.py; workspace/models.py", "Actual entity fields, constraints, indexes and Django on_delete policies."),
        ("accounts/ views, forms, services and erasure; vault/ views, services and previews; workspace/ views and services", "Validation, current permissions, cleanup, quotas, group messaging and account lifecycle."),
        ("config/settings.py; config/environment.py; render.yaml; build.sh; start.sh", "Production environment, PostgreSQL, private storage, static files, migrations and Gunicorn startup."),
        ("README.md; docs/SETUP.md; docs/RENDER_DEPLOYMENT.md", "Local/test and owner-operated production setup."),
        ("docs/SDD_COMPATIBILITY_REVIEW.md; docs/ORIGINAL_FEATURE_PARITY.md", "Earlier feature/rule mappings and historical restoration evidence; read their dates."),
        ("docs/compact-avatar/django-tests.txt", "Committed complete 242-test local run; historical snapshot, not rerun for this PDF."),
    ], [250, CONTENT - 250], compact=True),
    p("Online references", "h2"),
    p(f'<link href="{REPOSITORY}/tree/{BASELINE}" color="#275F34">Reviewed application source (main snapshot)</link><br/>'
      f'<link href="{REPOSITORY}/pull/43" color="#275F34">PR #43 - develop into main</link><br/>'
      f'<link href="{REPOSITORY}/actions/runs/47889304913" color="#275F34">GitHub Actions - current 242-test CI run</link><br/>'
      f'<link href="{DEPLOYMENT}" color="#275F34">Public deployment - WeFiles</link><br/>'
      '<link href="https://render.com/docs/free" color="#275F34">Render free-service limits and availability</link>'),
    p("8.2 Document validation", "h2"),
    p("Cover identity, deployment/repository links and filename are supplied. F-01-F-15 and BR-01-BR-22 remain traceable. All diagram entities have dictionary entries; FK policies and the non-FK session binding are explicit. Unbuilt features are excluded or future work. The PDF is text-searchable, has clickable references, bookmarks and numbered pages."),
])


class SDDDocument(BaseDocTemplate):
    def __init__(self, destination):
        super().__init__(str(destination), pagesize=A4, leftMargin=MARGIN,
                         rightMargin=MARGIN, topMargin=47, bottomMargin=42,
                         title="WeFiles - Software Design Document (As Built)",
                         author="Jumao-as, John Nimuel A.",
                         subject="G1 - implemented Django system and Render/Supabase deployment")
        self.addPageTemplates(PageTemplate("SDD", frames=[Frame(
            MARGIN, 42, CONTENT, HEIGHT - 89, leftPadding=0, rightPadding=0,
            topPadding=0, bottomPadding=0,
        )], onPage=self.furniture))

    def furniture(self, canvas, document):
        canvas.saveState()
        if document.page > 1:
            canvas.setFont("SDD", 8)
            canvas.setFillColor(MUTED)
            canvas.drawString(MARGIN, HEIGHT - 29, "WeFiles / Software Design Document")
            canvas.drawRightString(WIDTH - MARGIN, HEIGHT - 29, "As built / Version 1.0")
            canvas.setStrokeColor(RULE)
            canvas.line(MARGIN, HEIGHT - 35, WIDTH - MARGIN, HEIGHT - 35)
        canvas.setFont("SDD", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 23, "Jumao-as, John Nimuel A. / G1 / December 8, 2026")
        canvas.drawRightString(WIDTH - MARGIN, 23, f"{document.page} / {len(PAGES)}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if getattr(flowable, "bookmark", None):
            self.canv.bookmarkPage(flowable.bookmark)
            self.canv.addOutlineEntry(flowable.getPlainText(), flowable.bookmark, 0)


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    story = []
    for index, items in enumerate(PAGES):
        if index:
            story.append(PageBreak())
        story.extend(items)
    document = SDDDocument(OUTPUT)
    document.build(story)
    # An overflow would invalidate the fixed contents and numbering. Do not ship it.
    if document.page != len(PAGES):
        raise RuntimeError(f"Expected {len(PAGES)} pages, rendered {document.page}; fix layout before delivery.")
    print(f"Built {OUTPUT.relative_to(ROOT)} ({document.page} pages)")


if __name__ == "__main__":
    build()
