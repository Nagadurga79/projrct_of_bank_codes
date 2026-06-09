import streamlit as st
import pandas as pd
import pytesseract
from PIL import Image
import pdf2image
import re
import numpy as np
import cv2
import tempfile

# =====================================================
# TESSERACT PATH
# =====================================================
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# =====================================================
# PAGE CONFIG
# =====================================================
st.set_page_config(
    page_title="Banking OCR Loan System",
    layout="wide"
)

st.title("🏦 Banking OCR Loan Processing System")

st.markdown("---")

# =====================================================
# COUNTRY
# =====================================================
col1, col2 = st.columns([8, 2])

with col2:

    country = st.selectbox(
        "🌍 Country",
        ["INDIA", "USA"]
    )

# =====================================================
# SESSION STATE
# =====================================================
if "extracted_data" not in st.session_state:

    st.session_state.extracted_data = {}

# =====================================================
# SIDEBAR
# =====================================================
menu = st.sidebar.radio(
    "Forms",
    [
        "Upload & Extract",
        "Personal Details",
        "Employment Details",
        "Loan Details",
        "Bank Statement Analysis",
        "Third Party Transactions"
    ]
)

# =====================================================
# PDF OCR
# =====================================================
def extract_text_from_pdf(file):

    images = pdf2image.convert_from_bytes(
        file.read()
    )

    final_text = ""

    for image in images:

        img = np.array(image)

        gray = cv2.cvtColor(
            img,
            cv2.COLOR_RGB2GRAY
        )

        text = pytesseract.image_to_string(
            gray,
            config='--oem 3 --psm 6'
        )

        final_text += text

    return final_text

# =====================================================
# IMAGE VALIDATION
# =====================================================
def validate_pan_image(gray):

    # -------------------------------------
    # BLUR CHECK
    # -------------------------------------
    blur_value = cv2.Laplacian(
        gray,
        cv2.CV_64F
    ).var()

    if blur_value < 80:

        return (
            False,
            "Blur image detected. Please upload a clearer PAN image."
        )

    # -------------------------------------
    # BRIGHTNESS CHECK
    # -------------------------------------
    brightness = np.mean(gray)

    if brightness < 50:

        return (
            False,
            "Dark image detected. Please upload brighter PAN image."
        )

    return (
        True,
        "Valid"
    )

# =====================================================
# CLEAN NAME
# =====================================================
def clean_name(text):

    text = re.sub(
        r'[^A-Za-z\s]',
        ' ',
        text
    )

    text = re.sub(
        r'\s+',
        ' ',
        text
    )

    return text.strip().upper()

# =====================================================
# VALID HUMAN NAME
# =====================================================
def is_valid_name(text):

    invalid_words = [
        "INCOME",
        "TAX",
        "DEPARTMENT",
        "INDIA",
        "GOVT",
        "GOVERNMENT",
        "DATE",
        "BIRTH",
        "SIGNATURE",
        "FATHER",
        "NAME",
        "CARD",
        "PERMANENT",
        "ACCOUNT",
        "NUMBER",
        "OF",
        "ISSUE"
    ]

    words = text.split()

    # -------------------------------------
    # WORD COUNT
    # -------------------------------------
    if len(words) < 2:

        return False

    if len(words) > 5:

        return False

    # -------------------------------------
    # INVALID KEYWORDS
    # -------------------------------------
    for bad in invalid_words:

        if bad in text:

            return False

    # -------------------------------------
    # TOO MANY SINGLE LETTERS
    # -------------------------------------
    single_count = 0

    for w in words:

        if len(w) == 1:

            single_count += 1

    if single_count >= 2:

        return False

    # -------------------------------------
    # MINIMUM CHARACTERS
    # -------------------------------------
    only_letters = text.replace(" ", "")

    if len(only_letters) < 6:

        return False

    return True
# =====================================================
# COUNTRY BASED ID EXTRACTION
# =====================================================
def extract_pan_details(country, image_path):

    img = cv2.imread(image_path)

    if img is None:

        return {
            "Error": "Image not found"
        }

    gray = cv2.cvtColor(
        img,
        cv2.COLOR_BGR2GRAY
    )

    # =================================================
    # USA - SSN CARD
    # =================================================
    if country.upper() == "USA":

        text = pytesseract.image_to_string(
            gray,
            lang='eng'
        )

        print(text)

        ssn_pattern = r'\d{3}[- ]\d{2}[- ]\d{4}'

        ssn = re.search(
            ssn_pattern,
            text
        )

        lines = [

            line.strip()

            for line in text.split('\n')

            if line.strip()
        ]

        name = ""

        for line in lines:

            if "SOCIAL SECURITY" in line.upper():
                continue

            if "SIGNATURE" in line.upper():
                continue

            if "THIS NUMBER" in line.upper():
                continue

            if re.search(ssn_pattern, line):
                continue

            if line.isupper():

                name = line

                break

        result = {

            "Country": "USA",

            "SSN Number":
            ssn.group()
            if ssn else "Not Found",

            "Customer Name":
            name
        }

        return result

    # =================================================
    # INDIA - PAN CARD
    # =================================================
    elif country.upper() == "INDIA":

        text = pytesseract.image_to_string(
            gray
        )

        print(text)

        pan = re.findall(
            r'[A-Z]{5}[0-9]{4}[A-Z]',
            text
        )

        dob = re.findall(
            r'\d{2}/\d{2}/\d{4}',
            text
        )

        lines = [

            line.strip()

            for line in text.split('\n')

            if line.strip()
        ]

        # =============================================
        # NAME EXTRACTION
        # =============================================
        customer_name = ""

        for i, line in enumerate(lines):

            if (
                "Name" in line
                and "Father" not in line
            ):

                if i + 1 < len(lines):

                    customer_name = (
                        lines[i + 1]
                        .strip()
                    )

        # =============================================
        # FATHER NAME EXTRACTION
        # =============================================
        father_name = ""

        for i, line in enumerate(lines):

            if "Father" in line:

                if i + 1 < len(lines):

                    father_name = (
                        lines[i + 1]
                        .replace("—", "")
                        .strip()
                    )

        # =============================================
        # CLEAN OUTPUT
        # =============================================
        customer_name = re.sub(
            r'[^A-Za-z\s]',
            '',
            customer_name
        ).strip().upper()

        father_name = re.sub(
            r'[^A-Za-z\s]',
            '',
            father_name
        ).strip().upper()

        result = {

            "Country": "India",

            "Customer Name":
            customer_name,

            "Father Name":
            father_name,

            "PAN Number":
            pan[0]
            if pan else "Not Found",

            "DOB":
            dob[0]
            if dob else "Not Found"
        }

        return result

    # =================================================
    # OTHER COUNTRIES
    # =================================================
    else:

        return {

            "Error":
            "Country not supported"
        }
# =====================================================
# UPLOAD & EXTRACT
# =====================================================
if menu == "Upload & Extract":

    st.subheader("📤 Upload Documents")

    pan_file = st.file_uploader(
        "Upload PAN Card",
        type=["jpg", "jpeg", "png", "pdf"]
    )

    aadhaar_file = st.file_uploader(
        "Upload Aadhaar Card",
        type=["jpg", "jpeg", "png", "pdf"]
    )

    bank_file = st.file_uploader(
        "Upload Bank Statement",
        type=["csv", "pdf", "xlsx"]
    )

    # =================================================
    # PAN OCR
    # =================================================
    if pan_file:

        st.success("PAN Uploaded")

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".png"
        ) as tmp:

            tmp.write(
                pan_file.read()
            )

            temp_path = tmp.name

        extracted = extract_pan_details(
            country,
            temp_path
        )

        st.subheader("🧠 PAN OCR Result")

        # ---------------------------------------------
        # ERROR
        # ---------------------------------------------
        if "error" in extracted:

            st.error(
                extracted["error"]
            )

        else:

            # -----------------------------------------
            # STORE SESSION
            # -----------------------------------------
            st.session_state.extracted_data[
                "Customer Name"
            ] = extracted.get(
                "Customer Name",
                ""
            )

            st.session_state.extracted_data[
                "Father Name"
            ] = extracted.get(
                "Father Name",
                ""
            )

            st.session_state.extracted_data[
                "PAN Number"
            ] = extracted.get(
                "PAN Number",
                ""
            )

            st.session_state.extracted_data[
                "DOB"
            ] = extracted.get(
                "DOB",
                ""
            )

            # -----------------------------------------
            # TABLE OUTPUT
            # -----------------------------------------
            # =============================================
            # INDIA OUTPUT
            # =============================================
            if country.upper() == "INDIA":

                details_df = pd.DataFrame({

                    "Field": [

                        "Customer Name",
                        "Father Name",
                        "PAN Number",
                        "DOB"
                    ],

                    "Value": [

                        extracted.get(
                            "Customer Name",
                            ""
                        ),

                        extracted.get(
                            "Father Name",
                            ""
                        ),

                        extracted.get(
                            "PAN Number",
                            ""
                        ),

                        extracted.get(
                            "DOB",
                            ""
                        )
                    ]
                })

            # =============================================
            # USA OUTPUT
            # =============================================
            elif country.upper() == "USA":

                details_df = pd.DataFrame({

                    "Field": [

                        "Customer Name",
                        "SSN Number"
                    ],

                    "Value": [

                        extracted.get(
                            "Customer Name",
                            ""
                        ),

                        extracted.get(
                            "SSN Number",
                            ""
                        )
                    ]
                })

            st.dataframe(details_df)

            # -----------------------------------------
            # OCR DEBUG
            # -----------------------------------------
  #          st.text_area(
   #             "PAN OCR TEXT",
    #            height=250
     #       )

    # =================================================
    # AADHAAR OCR
    # =================================================
    if aadhaar_file:

        st.success("Aadhaar Uploaded")

        if "image" in aadhaar_file.type:

            image = Image.open(
                aadhaar_file
            ).convert("RGB")

            img = np.array(image)

            img = cv2.cvtColor(
                img,
                cv2.COLOR_RGB2BGR
            )

            gray = cv2.cvtColor(
                img,
                cv2.COLOR_BGR2GRAY
            )

            text = pytesseract.image_to_string(
                gray,
                config='--oem 3 --psm 6'
            )

        else:

            text = extract_text_from_pdf(
                aadhaar_file
            )

        clean_text = (
            text.replace("\n", " ")
                .replace("-", " ")
        )

        aadhaar_patterns = [
            r'\d{4}\s\d{4}\s\d{4}',
            r'\d{12}'
        ]

        aadhaar_number = "Not Found"

        for pattern in aadhaar_patterns:

            match = re.search(
                pattern,
                clean_text
            )

            if match:

                digits = re.sub(
                    r'\D',
                    '',
                    match.group()
                )

                if len(digits) == 12:

                    aadhaar_number = (
                        f"{digits[:4]} "
                        f"{digits[4:8]} "
                        f"{digits[8:]}"
                    )

                    break

        st.session_state.extracted_data[
            "Aadhaar Number"
        ] = aadhaar_number

        aadhaar_df = pd.DataFrame({

            "Field": [
                "Aadhaar Number"
            ],

            "Value": [
                aadhaar_number
            ]
        })

        st.table(aadhaar_df)

    # =================================================
    # BANK STATEMENT
    # =================================================
    if bank_file:

        st.success("Bank Statement Uploaded")

        if bank_file.type == "text/csv":

            df = pd.read_csv(
                bank_file
            )

            text = df.to_string()

        else:

            text = extract_text_from_pdf(
                bank_file
            )

        income = re.findall(
            r"\d{1,3}(?:,\d{2,3})+",
            text
        )

        income_value = (
            ", ".join(income[:5])
            if income else "Not Found"
        )

        st.session_state.extracted_data[
            "Income"
        ] = income_value

        bank_df = pd.DataFrame({

            "Field": [
                "Income"
            ],

            "Value": [
                income_value
            ]
        })

        st.table(bank_df)

    # =================================================
    # FINAL OUTPUT
    # =================================================
    if st.session_state.extracted_data:

        st.subheader(
            "📊 Final Extracted Structured Data"
        )

        final_df = pd.DataFrame({

            "Field":
            list(
                st.session_state.extracted_data.keys()
            ),

            "Value":
            list(
                st.session_state.extracted_data.values()
            )
        })

        st.table(final_df)

# =====================================================
# PERSONAL DETAILS
# =====================================================
elif menu == "Personal Details":

    st.subheader(
        "👤 Personal Details"
    )

    data = st.session_state.extracted_data

    personal_df = pd.DataFrame({

        "Field": [
            "Customer Name",
            "Father Name",
            "PAN Number",
            "Aadhaar Number",
            "DOB"
        ],

        "Value": [
            data.get("Customer Name", ""),
            data.get("Father Name", ""),
            data.get("PAN Number", ""),
            data.get("Aadhaar Number", ""),
            data.get("DOB", "")
        ]
    })

    st.table(personal_df)

# =====================================================
# EMPLOYMENT DETAILS
# =====================================================
elif menu == "Employment Details":

    st.subheader(
        "💼 Employment Details"
    )

    data = st.session_state.extracted_data

    emp_df = pd.DataFrame({

        "Field": [
            "Income"
        ],

        "Value": [
            data.get("Income", "")
        ]
    })

    st.table(emp_df)

# =====================================================
# LOAN DETAILS
# =====================================================
elif menu == "Loan Details":

    st.subheader(
        "🏠 Loan Details"
    )

    loan_df = pd.DataFrame({

        "Field": [
            "Loan Type",
            "Loan Amount",
            "Tenure"
        ],

        "Value": [
            "Home Loan",
            "₹2 Cr",
            "20 Years"
        ]
    })

    st.table(loan_df)
 # =====================================================
# BANK STATEMENT ANALYSIS
# =====================================================
elif menu == "Bank Statement Analysis":

    st.subheader("🏦 Bank Statement Fraud Analysis")

    bank_pdf = st.file_uploader(
        "Upload Bank Statement PDF",
        type=["pdf"]
    )

    if bank_pdf:

        import pdfplumber

        all_rows = []

        # =============================================
        # SAVE TEMP PDF
        # =============================================
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as tmp:

            tmp.write(bank_pdf.read())

            temp_pdf_path = tmp.name

        # =============================================
        # EXTRACT TABLE
        # =============================================
        with pdfplumber.open(temp_pdf_path) as pdf:

            for page in pdf.pages:

                table = page.extract_table()

                if table:

                    if not all_rows:

                        all_rows.extend(table)

                    else:

                        all_rows.extend(table[1:])

        # =============================================
        # CREATE DATAFRAME
        # =============================================
        df = pd.DataFrame(
            all_rows[1:],
            columns=all_rows[0]
        )

        st.subheader("📋 Full Transactions")

        st.dataframe(df)

        # =============================================
        # CLEAN DATA
        # =============================================
        for col in ["Credit", "Debit", "Balance"]:

            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
            )

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

        # =============================================
        # SALARY FILTER
        # =============================================
        salary_df = df[
            df["Description"]
            .str.contains(
                "SALARY",
                case=False,
                na=False
            )
        ]

        st.subheader("💰 Salary Transactions")

        st.dataframe(salary_df)

        # =============================================
        # MAX SALARY
        # =============================================
        max_salary = salary_df["Credit"].max()

        annual_salary = max_salary * 12

        st.success(
            f"Maximum Monthly Salary: ₹{max_salary:,.0f}"
        )

        st.success(
            f"Annual Salary: ₹{annual_salary:,.0f}"
        )

        # =============================================
        # DATE CONVERSION
        # =============================================
        df["Date"] = pd.to_datetime(
            df["Date"],
            format="%d-%b-%Y"
        )

        df["Month"] = (
            df["Date"]
            .dt.to_period("M")
        )

        # =============================================
        # CREDIT ANALYSIS
        # =============================================
        credit_df = df[
            df["Credit"].notna()
        ]

        monthly_max_credit = credit_df.loc[
            credit_df.groupby("Month")["Credit"].idxmax()
        ]

        st.subheader("📈 Monthly Maximum Credits")

        st.dataframe(monthly_max_credit)

        suspicious_credits = monthly_max_credit[
            monthly_max_credit["Credit"] > annual_salary
        ]

        st.subheader("🚨 Suspicious Credits")

        if suspicious_credits.empty:

            st.success(
                "No Suspicious Credits Found"
            )

        else:

            st.dataframe(
                suspicious_credits
            )

        # =============================================
        # DEBIT ANALYSIS
        # =============================================
        debit_df = df[
            df["Debit"].notna()
        ]

        max_debit_month = debit_df.loc[
            debit_df.groupby("Month")["Debit"].idxmax()
        ]

        st.subheader("📉 Monthly Maximum Debits")

        st.dataframe(max_debit_month)

        suspicious_debits = max_debit_month[
            max_debit_month["Debit"] > annual_salary
        ]

        st.subheader("🚨 Suspicious Debits")

        if suspicious_debits.empty:

            st.success(
                "No Suspicious Debits Found"
            )

        else:

            st.dataframe(
                suspicious_debits
            )

        # =============================================
        # FINAL SUSPICIOUS
        # =============================================
        suspicious_transactions = pd.concat(
            [
                suspicious_credits,
                suspicious_debits
            ]
        ).sort_values("Date")

        st.subheader(
            "🔥 Final Suspicious Transactions"
        )

        if suspicious_transactions.empty:

            st.success(
                "No Fraudulent Transactions Found"
            )

        else:

            st.dataframe(
                suspicious_transactions
            )
# =====================================================
# THIRD PARTY TRANSACTIONS
# =====================================================
elif menu == "Third Party Transactions":

    st.subheader(
        "🧾 Third Party Transaction Detection"
    )

    third_party_pdf = st.file_uploader(
        "Upload Bank Statement PDF",
        type=["pdf"]
    )

    if third_party_pdf:

        import pdfplumber

        # =============================================
        # SAVE TEMP PDF
        # =============================================
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as tmp:

            tmp.write(
                third_party_pdf.read()
            )

            temp_pdf_path = tmp.name

        # =============================================
        # EXTRACT TEXT
        # =============================================
        text = ""

        with pdfplumber.open(temp_pdf_path) as pdf:

            for page in pdf.pages:

                extracted_text = (
                    page.extract_text()
                )

                if extracted_text:

                    text += (
                        extracted_text + "\n"
                    )

        # =============================================
        # SPLIT LINES
        # =============================================
        lines = text.split("\n")

        third_party = []

        # =============================================
        # IGNORE KEYWORDS
        # =============================================
        ignore_keywords = [

            "SALARY",
            "ATM",
            "BILL",
            "GROCERY",
            "RECHARGE",
            "INTEREST",
            "RESTAURANT",
            "SELF",
            "OWN ACCOUNT"
        ]

        # =============================================
        # FIND THIRD PARTY UPI
        # =============================================
        for line in lines:

            if "UPI" in line.upper():

                # Skip normal transactions
                if any(
                    word in line.upper()
                    for word in ignore_keywords
                ):

                    continue

                third_party.append(line)

        # =============================================
        # TABLE OUTPUT
        # =============================================
        st.subheader(
            "🚨 Third Party Transactions"
        )

        if third_party:

            third_party_df = pd.DataFrame({

                "Third Party Transactions":
                third_party
            })

            st.dataframe(
                third_party_df
            )

        else:

            st.success(
                "No Third Party Transactions Found"
            )

# =====================================================
# FOOTER
# =====================================================
st.markdown("---")

st.caption(
    "Version 11 - Smart Banking OCR System"
)