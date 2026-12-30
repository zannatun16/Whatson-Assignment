"""Builds lead-generation.xlsx. Run: python business-development/build_leads.py (needs openpyxl)."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

COLUMNS = [
    ("Business name", 24), ("Website", 36), ("Industry", 18), ("Area and size", 28), ("Public contact channel", 34),
    ("What their public pages show", 44), ("Automation opportunity", 44), ("Recommended service", 28),
    ("First pilot to offer", 38), ("Check before contact", 38), ("Need (1-5)", 11), ("Ease (1-5)", 11),
    ("Priority score", 10), ("Status", 15),
]
LEADS = [
    ("Balgores Property", "https://www.balgoresproperty.co.uk/", "Estate and letting agent", "Essex and Kent, 12+ branches",
     "Lettings, Hornchurch: 01708 478 333\nForm: balgoresproperty.co.uk/branches/",
     "Branches list their own numbers, and one web form asks the visitor to choose a branch. The lettings arm says it manages over 1,900 properties. No live chat was mentioned on the pages checked.",
     "Tenant repair reports, viewing requests and landlord questions could be sorted and sent to the right branch at any hour.",
     "AI customer support chatbot, with workflow automation", "Tenant repairs chatbot for one branch, passing complete reports to the lettings team",
     "Ask which property software they use and whether it has an API.", 5, 3),
    ("The Pet Vet", "https://www.thepetvet.co.uk/", "Veterinary practice", "England, 13 surgeries listed",
     "Barnsley: 01226 297125, barnsley@thepetvet.co.uk\nForm: thepetvet.co.uk/contact/",
     "Open 7 days a week. Online booking has a separate page for each surgery, and the contact form asks for the surgery and pet type. No live chat was mentioned.",
     "Routine calls about booking, registration and opening times could be handled automatically, with every clinical question passed to staff.",
     "AI voice agent", "Overflow calls at one surgery: bookings and registrations only",
     "The pages don't state the legal entity. Confirm it before sending marketing email.", 4, 3),
    ("Slee Blackwell Solicitors LLP", "https://www.sleeblackwell.co.uk/", "Legal services", "South West and London, nine offices listed",
     "New enquiries: 0333 888 0404\nForm: sleeblackwell.co.uk/contact",
     "One helpline and a general form take new enquiries, and a separate tool gives instant conveyancing quotes. No live chat was mentioned.",
     "New enquiries could be sorted by area of law and checked for missing facts before a person calls back.",
     "Workflow automation with CRM integration", "Intake workflow for one practice area, with no legal advice given by AI",
     "Regulated by the SRA. Agree confidentiality and data handling first.", 4, 2),
    ("Nigel Stoves Plumbing And Heating Limited", "http://www.nigelstoves.co.uk/", "Plumbing and heating", "Stockton-on-Tees area, family firm founded 1984",
     "Office: 01642 588864\nenquiries@nigelstoves.co.uk",
     "Customers are asked to phone for estimates. A Which? Trusted Traders profile lists 24-hour opening. No online booking was mentioned.",
     "Calls that arrive during jobs or overnight could be answered, with urgent faults passed straight to an engineer.",
     "AI voice agent", "Out-of-hours call answering and boiler service bookings",
     "Agree the gas emergency script first: it must direct callers to 0800 111 999.", 5, 4),
    ("In Town Automotive", "https://www.intownautomotive.co.uk/", "Vehicle servicing and MOT", "Northampton and Kettering, two branches",
     "Main line: 01604 666 700\nCallback form on the website",
     "Online MOT and service booking, plus a callback form that asks for the registration number. Offers fleet services. No live chat was mentioned.",
     "Callback requests could be answered at once, and MOT reminders sent to customers who have agreed to them.",
     "Workflow automation and social media automation", "Instant callback replies and MOT reminders at one branch",
     "Endole lists the operator as Online Automotive Limited. Confirm this at Companies House.", 3, 4),
]
SOURCES = [
    ("Balgores Property", "https://www.balgoresproperty.co.uk/", "Branches, services, online valuation"),
    ("Balgores Property", "https://www.balgoresproperty.co.uk/branches/", "Branch phone numbers, contact form"),
    ("Balgores Property", "https://www.propertymark.co.uk/company/balgores-lettings-limited.html", "Properties under management"),
    ("The Pet Vet", "https://www.thepetvet.co.uk/locations", "Surgeries, Barnsley contact details, booking"),
    ("The Pet Vet", "https://www.thepetvet.co.uk/contact/", "Contact form, seven-day opening"),
    ("Slee Blackwell Solicitors LLP", "https://www.sleeblackwell.co.uk/contact", "Helpline and enquiry form"),
    ("Slee Blackwell Solicitors LLP", "https://www.sleeblackwell.co.uk/legal-articles/get-an-instant-conveyancing-quote", "Legal entity, offices, quote tool"),
    ("Nigel Stoves", "http://www.nigelstoves.co.uk/", "Services, office number, history, estimates by phone"),
    ("Nigel Stoves", "https://trustedtraders.which.co.uk/businesses/nigel-stoves-plumbing-heating-ltd/", "Email address, listed hours, company name"),
    ("In Town Automotive", "https://www.intownautomotive.co.uk/", "Branches, phone, booking, callback form"),
    ("In Town Automotive", "https://open.endole.co.uk/insight/brand/101989-in-town-automotive", "Operating company"),
]
FONT = "Arial"
HEAD = PatternFill("solid", fgColor="1A1A1A")
INPUT = PatternFill("solid", fgColor="FFF6D6")
EDGE = Border(bottom=Side(style="thin", color="D6D6D6"))


def header(sheet, row, names):
    for column, name in enumerate(names, 1):
        cell = sheet.cell(row, column, name)
        cell.font, cell.fill = Font(name=FONT, bold=True, color="FFFFFF"), HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")


book = Workbook()
sheet = book.active
sheet.title = "Leads"
sheet["A1"] = "UK businesses that could benefit from AI automation"
sheet["A1"].font = Font(name=FONT, bold=True, size=16)
sheet["A2"] = ("Public business information, checked on 28 December 2026. None of these businesses has been contacted. "
               "Yellow cells are judgements you can change; the score uses the weights on the Scoring sheet.")
sheet["A2"].font = Font(name=FONT, color="5C5C5C")
header(sheet, 4, [name for name, _ in COLUMNS])
sheet.row_dimensions[4].height = 32
for index, (_, width) in enumerate(COLUMNS):
    sheet.column_dimensions[chr(65 + index)].width = width
for row, lead in enumerate(LEADS, 5):
    for column, value in enumerate([*lead, f"=K{row}*Scoring!$B$4+L{row}*Scoring!$B$5", "Not contacted"], 1):
        cell = sheet.cell(row, column, value)
        cell.font, cell.border = Font(name=FONT, size=10, bold=column == 1), EDGE
        cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if column in (11, 12, 13) else "left")
    sheet.cell(row, 2).hyperlink = lead[1]
    sheet.cell(row, 2).font = Font(name=FONT, size=10, color="0563C1", underline="single")
    for column in (11, 12):
        sheet.cell(row, column).fill = INPUT
        sheet.cell(row, column).font = Font(name=FONT, size=10, color="0000FF")
    sheet.cell(row, 13).number_format = "0.0"
    sheet.row_dimensions[row].height = 92
last = 4 + len(LEADS)
status = DataValidation(type="list", formula1='"Not contacted,Contacted,Meeting booked,Proposal sent,Won,Not a fit"', allow_blank=False)
marks = DataValidation(type="whole", operator="between", formula1="1", formula2="5", showErrorMessage=True, error="Enter a whole number from 1 to 5.")
sheet.add_data_validation(status), sheet.add_data_validation(marks)
status.add(f"N5:N{last}"), marks.add(f"K5:L{last}")
sheet.freeze_panes = "B5"
sheet.auto_filter.ref = f"A4:N{last}"
sheet.page_setup.orientation, sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = "landscape", 1, 0
sheet.sheet_properties.pageSetUpPr.fitToPage = True

scoring = book.create_sheet("Scoring")
scoring["A1"] = "How the priority score works"
scoring["A1"].font = Font(name=FONT, bold=True, size=14)
header(scoring, 3, ["Factor", "Weight", "What it means"])
for row, values in enumerate([
    ("Need", 0.6, "How much public evidence there is of enquiries that depend on phone calls, forms or manual sorting"),
    ("Ease", 0.4, "How simple a first pilot looks: fewer systems, fewer branches and less regulation score higher"),
    ("Total", "=SUM(B4:B5)", "Should be 100%"),
], 4):
    for column, value in enumerate(values, 1):
        cell = scoring.cell(row, column, value)
        cell.font, cell.alignment = Font(name=FONT), Alignment(wrap_text=True, vertical="top")
    scoring.cell(row, 2).number_format = "0%"
for name in ("B4", "B5"):
    scoring[name].fill, scoring[name].font = INPUT, Font(name=FONT, color="0000FF")
scoring["A8"] = "Scores are my judgement from public pages, not measured data. Confirm them in a first conversation."
scoring["A8"].font = Font(name=FONT)
for column, width in (("A", 14), ("B", 10), ("C", 80)):
    scoring.column_dimensions[column].width = width

sources = book.create_sheet("Sources")
header(sources, 1, ["Business", "Page", "Used for"])
for row, values in enumerate(SOURCES, 2):
    for column, value in enumerate(values, 1):
        sources.cell(row, column, value).font = Font(name=FONT, size=10)
    sources.cell(row, 2).hyperlink = values[1]
for column, width in (("A", 30), ("B", 88), ("C", 50)):
    sources.column_dimensions[column].width = width
book.save(Path(__file__).with_name("lead-generation.xlsx"))
