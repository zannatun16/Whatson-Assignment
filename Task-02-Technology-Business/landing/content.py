"""Page content in one place.

The FAQ answers feed three things: the visible FAQ, the FAQPage structured data and the
chatbot demo. Keeping one copy means they can never disagree.
"""

SERVICES = ["AI chatbot", "AI voice agent", "Social media automation", "Workflow automation", "Not sure yet"]

CALL = [
    ("Agent", "Good evening, you're through to Meadow Heating's virtual assistant. How can I help?"),
    ("Caller", "My boiler's lost pressure. Can someone come tomorrow?"),
    ("Agent", "I can book that. I have 8 to 10 or 1 to 3. Which suits you?"),
    ("Caller", "Eight to ten, please."),
    ("Agent", "Booked. You'll get a text to confirm. If you smell gas, hang up and call 0800 111 999 now."),
]

POSTS = [
    ("Monday", "Before and after photos from last week's job", "Approved"),
    ("Wednesday", "Answer to a question customers asked this week", "Approved"),
    ("Friday", "Appointments still free next week", "Waiting for your approval"),
]

WORKFLOW = [
    ("An enquiry arrives", "From your website, inbox or phone line."),
    ("It is checked and sorted", "Duplicates are merged and urgent requests are flagged."),
    ("Your CRM is updated", "The lead gets an owner and a follow-up date."),
    ("The customer hears back", "They get a confirmation, and your team gets the details."),
]

BENEFITS = [
    ("Fewer missed enquiries", "Calls and messages are answered in the evening, at weekends and when every line is busy."),
    ("Less retyping", "Details go into your CRM, calendar or spreadsheet once, without copying and pasting."),
    ("Faster first replies", "Customers get an answer or a booking straight away, and complex questions reach a person with the context attached."),
    ("Your team stays in charge", "You decide what AI may answer, what needs approval and when a person takes over."),
]

USE_CASES = [
    ("Trades and home services", "Calls come in while engineers are on a job", "A voice agent takes the details, flags emergencies and books a visit"),
    ("Lettings and estate agents", "Tenants and applicants ask the same questions every day", "A chatbot logs repairs, answers from your guides and books viewings"),
    ("Clinics and vets", "Reception is busiest when most people ring", "A voice agent handles bookings and changes, and passes clinical questions to staff"),
    ("Solicitors and accountants", "New enquiries need details before anyone can quote", "A workflow gathers the facts, checks for gaps and creates the CRM record"),
    ("Garages and workshops", "MOT and service reminders depend on someone remembering", "A workflow sends reminders to customers who agreed to them, with a booking link"),
]

STEPS = [
    ("Map one process", "We look at where enquiries or hours are being lost and choose one place to start."),
    ("Build and test a pilot", "We build it with your content, then test it with real questions before customers see it."),
    ("Measure, then decide", "We compare results with the figures you started with. You extend it only if it earns its place."),
]

FAQS = [
    ("What is AI automation for a business?",
     "AI automation uses software to handle repetitive work that involves language, such as answering common questions, booking appointments, sorting enquiries and updating records. It follows limits that you set and passes anything outside them to a person.",
     "what is ai automation mean meaning explain"),
    ("How much does AI automation cost in the UK?",
     "The cost depends on how many conversations you handle, which systems need connecting and how much testing is needed. We quote a fixed price for a pilot after a first call, and list any monthly software or call charges separately so you can see the full cost.",
     "cost price pricing much expensive budget quote fee fees charge"),
    ("How long does it take to set up an AI chatbot?",
     "It depends mainly on how ready your content is. A chatbot that answers from existing pages is the quickest to set up, while one that books appointments or updates a CRM needs more testing. We agree the dates with you before work starts.",
     "long time setup set quickly weeks days launch start"),
    ("Will customers know they are talking to AI?",
     "Yes. Our chatbots and voice agents say that they are automated at the start of the conversation, and customers can ask for a person at any point.",
     "know talking robot human person real tell speak someone"),
    ("Can AI voice agents make sales calls in the UK?",
     "Only with care. UK rules (PECR) say that automated marketing calls need the person's specific consent, and that applies to business numbers too. We use voice agents to answer incoming calls and to call back people who have asked for it, rather than for cold calling.",
     "sales calls telesales cold calling legal law pecr outbound marketing"),
    ("Is AI automation compliant with UK GDPR?",
     "It can be, if it is set up properly. Before launch we agree which personal data is used, why, where it is stored and when it is deleted. We also put a data processing agreement in place, and keep special category data such as health details out of scope unless there is a clear lawful basis.",
     "gdpr data protection privacy secure security compliant personal stored"),
    ("Does it work with the systems we already use?",
     "Usually, yes. If your CRM, calendar, phone system or spreadsheet has an API or accepts webhooks, we can connect to it. Where there is no connection, we'll tell you before you spend anything.",
     "work systems crm hubspot salesforce google sheets calendar integrate integration connect software"),
    ("What happens when the AI doesn't know the answer?",
     "It says so, takes the customer's details and passes the conversation to your team. It is limited to the content you approve, and we review the questions it couldn't answer to improve it.",
     "wrong mistake doesn't know answer unsure error handover fail"),
]

FALLBACK = "I can't answer that from the information on this page. Send the form below and a person will reply."
STOP_WORDS = {"what", "is", "it", "does", "do", "the", "a", "ai", "to", "how"}


def demo_answer(question):
    """Pick the FAQ whose keywords best match. This is a rule-based demo, not an AI model."""
    words = {w.strip("?.,!'\"").lower().replace("’", "'") for w in question.split()} - STOP_WORDS
    best = max(FAQS, key=lambda faq: len(words & set(faq[2].split())))
    return best[1] if words & set(best[2].split()) else FALLBACK
