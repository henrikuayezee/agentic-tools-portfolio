# SME Database Data Collection Strategy: Forms vs. CSV

When it comes to building a highly detailed database—especially one where you want "too much information" perfectly organized—**using a digital form is highly recommended over a CSV/Excel template**. 

Here is a breakdown of why a Form is the better choice, followed by recommendations on how to structure it to capture all that rich detail.

## Why a Form wins over a CSV file:

1. **Better User Experience (UX):** Asking an expert to fill out a massive CSV file with dozens of columns feels like homework. Forms (like Google Forms, Typeform, or Jotform) allow you to break down a massive questionnaire into manageable, bite-sized sections or pages (e.g., Page 1: Basics, Page 2: Experience, Page 3: Availability).
2. **Conditional Logic (Crucial for Detail):** With a form, you can use branching paths. For example, if someone selects "Medical Expert", the form can expand to ask about their specific medical licenses. If they select "Legal Review", it asks about their Bar admission. A CSV cannot do this elegantly, meaning people have to skip over irrelevant columns, which causes confusion.
3. **Data Validation (No messy data):** If you give someone a CSV, they might type "five years" instead of the number "5", or put their phone number in the email column. Forms force them to use the correct format (dropdown menus, checkboxes, strict date formats), ensuring your final database is clean and filterable.
4. **File Uploads:** A form allows experts to easily attach their CVs, certifications, sample work, or ID documents directly. You cannot attach a PDF inside a CSV file.
5. **Back-end Integration:** Digital forms automatically dump the submitted data into a CSV, Google Sheet, or database anyway. You get the clean spreadsheet you want without forcing the SME to look at a spreadsheet.

## Recommended Tool Stack
* **Airtable or Smartsheet:** These are fantastic because they act as both the Form builder AND the Database. You can create a highly detailed relational database and generate a public form from it.
* **Jotform or Typeform:** Excellent for very long, detailed questionnaires because they present questions beautifully and save progress.
* **Google Forms / Microsoft Forms:** Good for starting out, though they might feel a bit limited if your questionnaire becomes incredibly complex.

## How to structure your "Detailed" Form
To make sure you capture everything you need for consultation, annotation, supervision, validation, and technical review roles, I recommend grouping your form into these sections:

### 1. General & Demographic Intel
* Full Legal Name & Preferred Name
* Location / Timezone (Critical for scheduling consultations)
* Native Languages & Fluency Levels (Speaking, Reading, Writing)
* LinkedIn Profile URL & Personal Portfolio/Website

### 2. Deep Domain Expertise & Education
* Primary Domain (e.g., Healthcare, Law, Engineering, Finance)
* Sub-niches (e.g., if Healthcare: Oncology, Pediatrics, Public Health)
* Highest Degree Achieved (and from what institution)
* Professional Certifications / Licenses (with Upload fields for proof)
* Years of active industry experience

### 3. Specific Role Capabilities
Have them check boxes for what they are willing/qualified to do, and ask follow-up questions for each:
* **Data Annotation:** Experience with specific annotation tools (Labelbox, Snorkel, etc.)?
* **Technical Review:** Code review experience? Peer review experience?
* **Consultation:** Hourly rate expectations? Willingness to hop on immediate calls?
* **Supervision/Validation:** Experience managing teams of junior annotators?

### 4. Availability & Logistics
* Preferred weekly hours commitment (1-5 hrs, 10-20 hrs, full-time?)
* Expected hourly compensation rate (in USD or local currency)
* Tool proficiency (Slack, Jira, Trello, Google Workspace, specialized software)
* Internet speed capability (sometimes necessary for remote video/audio tasks)

### 5. Vetting / Security
* Willingness to sign an NDA?
* Brief screening question (e.g., "In 2-3 sentences, describe a complex problem you recently solved in your field" - this helps assess their written communication skills immediately).
