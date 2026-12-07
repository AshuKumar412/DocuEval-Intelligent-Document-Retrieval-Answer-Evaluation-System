"""Deterministic generator for DocuEval's 18-document synthetic enterprise corpus and 50-question benchmark."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

SYNTHETIC_BANNER = "SYNTHETIC ENTERPRISE BENCHMARK DATA – NOT REAL COMPANY DOCUMENTS"

DOCUMENTS: List[Dict[str, Any]] = [
    {
        "doc_id": "DOC-001",
        "filename": "DOC-001_Parental_Leave_Policy_v1_2024.txt",
        "title": "Parental Leave Policy (Archived v1.0)",
        "category": "Parental leave policies",
        "version": "1.0",
        "effective_date": "2024-01-01",
        "topics": "archived parental leave, 12 weeks, 2024 policy",
        "pages": [
            (
                "Section 1.1 – Scope and Eligibility (2024 Archived Policy)\n"
                "This archived version 1.0 of the Parental Leave Policy was effective from January 1, 2024 through December 31, 2025. "
                "Under the 2024 policy, full-time employees with at least 12 months of continuous service were eligible for 12 weeks of paid parental leave. "
                "Part-time employees working at least 20 hours per week received 6 weeks of pro-rated paid parental leave."
            ),
            (
                "Section 1.2 – Notice and Documentation (2024 Archived Policy)\n"
                "Employees were required to submit Form HR-104 at least 30 calendar days before leave start. "
                "This version has been superseded by Version 2.0 effective January 1, 2026."
            ),
        ],
    },
    {
        "doc_id": "DOC-002",
        "filename": "DOC-002_Parental_Leave_Policy_v2_2026.txt",
        "title": "Parental Leave Policy (Current v2.0)",
        "category": "Parental leave policies",
        "version": "2.0",
        "effective_date": "2026-01-01",
        "topics": "current parental leave, 18 weeks primary, 10 weeks secondary, adoption",
        "pages": [
            (
                "Section 2.1 – Current Paid Parental Leave Entitlement (2026)\n"
                "Effective January 1, 2026, Version 2.0 supersedes Version 1.0. "
                "All regular full-time employees are eligible from day one of employment—no 12-month waiting period is required. "
                "Primary caregivers receive 18 weeks of 100% paid parental leave, and secondary caregivers receive 10 weeks of 100% paid parental leave."
            ),
            (
                "Section 2.2 – Adoption, Foster Care, and Phased Return\n"
                "Adoption and foster placement carry identical paid leave entitlements (18 weeks primary, 10 weeks secondary). "
                "Leave may be taken continuously or intermittently within 12 months of birth or placement. "
                "Returning parents may opt for a 4-week phased return at 80% hours with 100% base pay."
            ),
        ],
    },
    {
        "doc_id": "DOC-003",
        "filename": "DOC-003_Employee_Handbook_2026.txt",
        "title": "Employee Handbook 2026",
        "category": "HR policies",
        "version": "4.2",
        "effective_date": "2026-01-15",
        "topics": "working hours, probation, code of conduct, bereavement, jury duty",
        "pages": [
            (
                "Section 3.1 – Standard Working Hours and Probation\n"
                "Standard core working hours are 9:30 AM to 5:30 PM local time, Monday through Friday (40 hours/week). "
                "New hires undergo a 90-day probationary review period with a formal check-in at day 45 and day 90."
            ),
            (
                "Section 3.2 – Bereavement and Jury Duty Leave\n"
                "Employees receive up to 5 days of paid bereavement leave for immediate family members and 2 days for extended family. "
                "Paid jury duty leave is granted for up to 15 business days per calendar year with court summons verification."
            ),
        ],
    },
    {
        "doc_id": "DOC-004",
        "filename": "DOC-004_Remote_Hybrid_Work_Policy_2026.txt",
        "title": "Remote & Hybrid Work Policy 2026",
        "category": "HR policies",
        "version": "3.0",
        "effective_date": "2026-02-01",
        "topics": "hybrid schedule, core hours, home office stipend, international remote",
        "pages": [
            (
                "Section 4.1 – Hybrid Attendance and Core Collaboration Hours\n"
                "Hybrid employees must work on-site at least 3 days per week (Tuesday, Wednesday, and Thursday are designated anchor days). "
                "All remote and hybrid staff must be reachable during core collaboration hours from 10:00 AM to 3:00 PM."
            ),
            (
                "Section 4.2 – Home Office Stipend and Temporary International Work\n"
                "Full-time employees receive a one-time 750 USD ergonomic home-office setup stipend plus 60 USD per month for high-speed internet. "
                "Temporary international remote work is capped at 20 business days per year with prior VP and Tax approval."
            ),
        ],
    },
    {
        "doc_id": "DOC-005",
        "filename": "DOC-005_Health_Wellness_Benefits_2026.txt",
        "title": "Employee Health & Wellness Benefits Guide 2026",
        "category": "Employee benefits",
        "version": "2026.1",
        "effective_date": "2026-01-01",
        "topics": "medical insurance, dental, vision, 401k match, wellness stipend",
        "pages": [
            (
                "Section 5.1 – Medical, Dental, and Vision Coverage\n"
                "The company covers 90% of medical insurance premiums for employees and 75% for eligible dependents on the PPO Gold Plan. "
                "Annual dental maximum benefit is 2,500 USD per person, and vision coverage includes 250 USD annual frame/lens allowance."
            ),
            (
                "Section 5.2 – Retirement 401(k) Match and Wellness Allowance\n"
                "The company matches 100% of employee 401(k) contributions up to 5% of base salary with immediate vesting. "
                "Every employee receives a 1,200 USD annual wellness reimbursement for gym memberships, mental health apps, or fitness equipment."
            ),
        ],
    },
    {
        "doc_id": "DOC-006",
        "filename": "DOC-006_PTO_Sabbatical_Policy_2026.txt",
        "title": "Annual PTO & Sabbatical Leave Policy",
        "category": "Employee benefits",
        "version": "2.1",
        "effective_date": "2026-01-01",
        "topics": "PTO accrual, carryover, sick leave, 5-year sabbatical, learning budget",
        "pages": [
            (
                "Section 6.1 – Paid Time Off (PTO) and Sick Leave\n"
                "Full-time employees accrue 22 days of paid vacation per year (1.83 days/month), increasing to 27 days after 5 years of tenure. "
                "Up to 5 unused PTO days may roll over to the next calendar year; excess days expire on December 31. "
                "Employees also receive 10 separate paid sick days annually."
            ),
            (
                "Section 6.2 – Sabbatical and Learning & Development Budget\n"
                "After 5 consecutive years of full-time service, employees earn a 4-week paid sabbatical. "
                "Each employee is granted 2,000 USD per year for conferences, certifications, and professional books."
            ),
        ],
    },
    {
        "doc_id": "DOC-007",
        "filename": "DOC-007_ApexBank_MSA_Contract.txt",
        "title": "ApexBank Master Services Agreement",
        "category": "Client contracts",
        "version": "1.4",
        "effective_date": "2025-07-01",
        "topics": "ApexBank contract, liability cap, payment terms, termination notice",
        "pages": [
            (
                "Section 7.1 – Term, Fees, and Payment Terms\n"
                "This Master Services Agreement between DocuEval Corp and ApexBank N.A. has an initial 36-month term starting July 1, 2025. "
                "Invoices are payable Net 45 days; late balances accrue interest at 1.5% per month."
            ),
            (
                "Section 7.2 – Liability Cap and Termination\n"
                "Aggregate contractual liability under this MSA is capped at 12 months of fees paid prior to the claim, except for confidentiality or IP breaches. "
                "Either party may terminate for convenience with 90 days written notice, or for uncured material breach after a 30-day cure period."
            ),
        ],
    },
    {
        "doc_id": "DOC-008",
        "filename": "DOC-008_ApexBank_Cloud_SLA_Tier1.txt",
        "title": "ApexBank Cloud Service-Level Agreement (Tier-1)",
        "category": "Service-level agreements",
        "version": "1.2",
        "effective_date": "2025-07-01",
        "topics": "ApexBank SLA, 99.95% uptime, P1 response 15 min, service credits",
        "pages": [
            (
                "Section 8.1 – Availability Guarantee and Support Response Times\n"
                "DocuEval Corp guarantees 99.95% monthly platform availability for ApexBank Tier-1 production workloads. "
                "Severity 1 (P1 Critical) incidents receive an initial engineering response within 15 minutes 24/7, and Severity 2 (P2 High) within 60 minutes."
            ),
            (
                "Section 8.2 – Service Credit Schedule\n"
                "If monthly uptime falls between 99.90% and 99.94%, ApexBank receives a 10% monthly fee credit. "
                "If monthly uptime falls below 99.90%, ApexBank receives a 25% monthly fee credit, capped at 30% of the monthly invoice."
            ),
        ],
    },
    {
        "doc_id": "DOC-009",
        "filename": "DOC-009_NorthStar_Health_SLA.txt",
        "title": "NorthStar Health Enterprise SLA",
        "category": "Service-level agreements",
        "version": "2.0",
        "effective_date": "2026-01-10",
        "topics": "NorthStar SLA, 99.99% uptime, HIPAA BAA, RTO 1 hour, RPO 15 min",
        "pages": [
            (
                "Section 9.1 – High-Availability Healthcare SLA\n"
                "NorthStar Health operates under Enterprise Tier-0 with a 99.99% monthly uptime guarantee and signed HIPAA Business Associate Agreement (BAA). "
                "Recovery Time Objective (RTO) is 1 hour and Recovery Point Objective (RPO) is 15 minutes."
            ),
            (
                "Section 9.2 – P1 Escalation and Credits\n"
                "P1 incidents for NorthStar Health require a 10-minute initial response and hourly executive updates. "
                "Any month below 99.99% triggers a 15% service credit, and below 99.90% triggers a 35% service credit."
            ),
        ],
    },
    {
        "doc_id": "DOC-010",
        "filename": "DOC-010_Vendor_Procurement_Policy.txt",
        "title": "Vendor Procurement & Contract Review Policy",
        "category": "Client contracts",
        "version": "1.1",
        "effective_date": "2025-11-01",
        "topics": "vendor approval, procurement thresholds, legal review, RFP",
        "pages": [
            (
                "Section 10.1 – Procurement Approval Thresholds\n"
                "Purchases up to 5,000 USD require Manager approval; 5,001 to 25,000 USD require Director approval; "
                "and contracts exceeding 25,000 USD require VP Finance, Legal, and InfoSec sign-off."
            ),
            (
                "Section 10.2 – Competitive Bidding and Vendor Audits\n"
                "Any annual vendor contract above 50,000 USD requires at least three competitive RFP bids and an annual SOC2 Type II review."
            ),
        ],
    },
    {
        "doc_id": "DOC-011",
        "filename": "DOC-011_Annual_Financial_Report_FY2023.txt",
        "title": "Annual Financial Report FY2023",
        "category": "Financial reports",
        "version": "Final",
        "effective_date": "2024-02-15",
        "topics": "FY2023 revenue, EBITDA, headcount, R&D spend",
        "pages": [
            (
                "Section 11.1 – FY2023 Revenue and Profitability\n"
                "For Fiscal Year 2023 (ended December 31, 2023), total annual revenue was 42.5 million USD, representing 18% year-over-year growth. "
                "Gross margin was 71.0%, and Adjusted EBITDA was 6.8 million USD."
            ),
            (
                "Section 11.2 – FY2023 R&D and Workforce\n"
                "FY2023 Research & Development expenditure totaled 9.2 million USD (21.6% of revenue), with year-end headcount of 215 full-time employees."
            ),
        ],
    },
    {
        "doc_id": "DOC-012",
        "filename": "DOC-012_Annual_Financial_Report_FY2024.txt",
        "title": "Annual Financial Report FY2024",
        "category": "Financial reports",
        "version": "Final",
        "effective_date": "2025-02-20",
        "topics": "FY2024 revenue, EBITDA, enterprise ARR, cash reserves",
        "pages": [
            (
                "Section 12.1 – FY2024 Revenue and ARR\n"
                "For Fiscal Year 2024, total annual revenue reached 54.0 million USD (27% YoY growth), driven by Enterprise ARR of 46.2 million USD. "
                "Gross margin improved to 74.2%, and Adjusted EBITDA rose to 10.5 million USD."
            ),
            (
                "Section 12.2 – FY2024 Cash Position and Headcount\n"
                "Year-end cash and cash equivalents stood at 28.4 million USD with zero long-term debt. Year-end headcount was 260 full-time employees."
            ),
        ],
    },
    {
        "doc_id": "DOC-013",
        "filename": "DOC-013_Annual_Financial_Report_FY2025.txt",
        "title": "Annual Financial Report FY2025",
        "category": "Annual reports",
        "version": "Final",
        "effective_date": "2026-02-18",
        "topics": "FY2025 revenue, net income, NRR 118%, AI cloud margin",
        "pages": [
            (
                "Section 13.1 – FY2025 Financial Highlights\n"
                "In Fiscal Year 2025, total revenue grew 31% to 70.8 million USD, with Enterprise Net Revenue Retention (NRR) of 118%. "
                "Gross margin reached 76.5%, Adjusted EBITDA was 16.4 million USD, and GAAP Net Income was 9.1 million USD."
            ),
            (
                "Section 13.2 – FY2025 Capital Allocation and Outlook\n"
                "R&D investment in FY2025 was 15.6 million USD, focused on local retrieval optimization and enterprise evaluation tooling. "
                "Year-end headcount reached 310 employees across North America, Europe, and India."
            ),
        ],
    },
    {
        "doc_id": "DOC-014",
        "filename": "DOC-014_Five_Year_Financial_Summary_2021_2025.txt",
        "title": "Five-Year Financial Summary (FY2021–FY2025)",
        "category": "Financial reports",
        "version": "1.0",
        "effective_date": "2026-03-01",
        "topics": "5-year revenue CAGR, FY2021-FY2025 table, operating cash flow",
        "pages": [
            (
                "Section 14.1 – Five-Year Revenue Trajectory\n"
                "Revenue over the five-year period was: FY2021: 24.0M USD, FY2022: 36.0M USD, FY2023: 42.5M USD, FY2024: 54.0M USD, FY2025: 70.8M USD. "
                "This represents a 5-year compound annual growth rate (CAGR) of 31.1%."
            ),
            (
                "Section 14.2 – Operating Cash Flow Summary\n"
                "Operating cash flow turned positive in FY2023 at 5.1M USD, increased to 11.2M USD in FY2024, and reached 18.0M USD in FY2025."
            ),
        ],
    },
    {
        "doc_id": "DOC-015",
        "filename": "DOC-015_InfoSec_Access_Control_Policy.txt",
        "title": "Information Security & Access Control Policy",
        "category": "Compliance policies",
        "version": "3.1",
        "effective_date": "2026-01-05",
        "topics": "MFA, password rotation, RBAC, TLS 1.3, AES-256",
        "pages": [
            (
                "Section 15.1 – Authentication and Access Control\n"
                "Phishing-resistant Multi-Factor Authentication (MFA) is mandatory for all production infrastructure, GitHub repositories, and corporate VPNs. "
                "Production access follows Role-Based Access Control (RBAC) and least-privilege principles with quarterly access reviews."
            ),
            (
                "Section 15.2 – Encryption Standards\n"
                "All data in transit must use TLS 1.2 or TLS 1.3, and all data at rest—including document stores and vector databases—must be encrypted using AES-256."
            ),
        ],
    },
    {
        "doc_id": "DOC-016",
        "filename": "DOC-016_SOC2_GDPR_Data_Retention_Standard.txt",
        "title": "SOC2 & GDPR Data Retention Standard",
        "category": "Compliance policies",
        "version": "2.0",
        "effective_date": "2026-01-20",
        "topics": "GDPR erasure 30 days, audit logs 7 years, backups 90 days",
        "pages": [
            (
                "Section 16.1 – Data Retention Schedules\n"
                "Security and audit logs are retained in immutable storage for 7 years. "
                "Automated encrypted database backups are retained for 90 days, while temporary processing files must be purged within 24 hours."
            ),
            (
                "Section 16.2 – GDPR Right to Erasure\n"
                "Verified GDPR deletion requests must be fulfilled across primary databases, backups/indexes, and object storage within 30 calendar days."
            ),
        ],
    },
    {
        "doc_id": "DOC-017",
        "filename": "DOC-017_Incident_Response_SOP.txt",
        "title": "Security Incident Response & Escalation SOP",
        "category": "Internal procedures",
        "version": "2.4",
        "effective_date": "2026-02-01",
        "topics": "SEV-1 containment, 72-hour breach notification, post-mortem 5 days",
        "pages": [
            (
                "Section 17.1 – Incident Classification and Containment\n"
                "SEV-1 security incidents must be acknowledged by the on-call Security Lead within 15 minutes and isolated within 60 minutes. "
                "Regulatory breach notifications (such as GDPR Article 33) must be filed within 72 hours of confirmation."
            ),
            (
                "Section 17.2 – Post-Incident Review\n"
                "A blameless Root Cause Analysis (RCA) document must be completed and signed off by Engineering Leadership within 5 business days of resolution."
            ),
        ],
    },
    {
        "doc_id": "DOC-018",
        "filename": "DOC-018_Travel_Expense_Procedure.txt",
        "title": "Corporate Travel & Expense Reimbursement Procedure",
        "category": "Internal procedures",
        "version": "1.8",
        "effective_date": "2026-01-01",
        "topics": "meal per diem 75 USD, flight cap, 30-day receipt submission",
        "pages": [
            (
                "Section 18.1 – Meals, Lodging, and Airfare Caps\n"
                "Domestic daily meal per diem is capped at 75 USD per day, and international meal per diem at 95 USD per day. "
                "Economy class is required for flights under 6 hours; premium economy is permitted for flights of 6 hours or longer."
            ),
            (
                "Section 18.2 – Submission Deadlines\n"
                "Itemized receipts are required for all expenses above 25 USD, and expense reports must be submitted within 30 calendar days of trip completion."
            ),
        ],
    },
]


# Exactly 50 questions matching the required category distribution:
# 8 + 7 + 8 + 8 + 7 + 6 + 6 = 50
QUESTIONS: List[Dict[str, Any]] = [
    # --- Category 1: HR and parental leave policies (8) ---
    {
        "question_id": "Q-001",
        "category": "HR and parental leave policies",
        "question": "How many weeks of paid parental leave does a primary caregiver receive under the current 2026 policy?",
        "expected_answer": "Under the current 2026 Parental Leave Policy (v2.0), a primary caregiver receives 18 weeks of 100% paid parental leave.",
        "answer_key": "18 weeks of 100% paid parental leave under v2.0 (2026).",
        "relevant_doc_ids": ["DOC-002"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 2.1"],
        "relevant_evidence": "Primary caregivers receive 18 weeks of 100% paid parental leave, and secondary caregivers receive 10 weeks of 100% paid parental leave.",
        "answerable": True,
        "essential_facts": ["18 weeks", "100% paid", "Version 2.0 (2026)"],
    },
    {
        "question_id": "Q-002",
        "category": "HR and parental leave policies",
        "question": "How many weeks of paid parental leave do secondary caregivers receive in 2026?",
        "expected_answer": "Secondary caregivers receive 10 weeks of 100% paid parental leave under the 2026 policy.",
        "answer_key": "10 weeks of 100% paid parental leave.",
        "relevant_doc_ids": ["DOC-002"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 2.1"],
        "relevant_evidence": "secondary caregivers receive 10 weeks of 100% paid parental leave.",
        "answerable": True,
        "essential_facts": ["10 weeks", "secondary caregivers"],
    },
    {
        "question_id": "Q-003",
        "category": "HR and parental leave policies",
        "question": "Is there a 12-month waiting period for parental leave eligibility under the 2026 policy?",
        "expected_answer": "No. Under the 2026 policy (v2.0), regular full-time employees are eligible from day one with no 12-month waiting period.",
        "answer_key": "No waiting period; eligible from day one.",
        "relevant_doc_ids": ["DOC-002"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 2.1"],
        "relevant_evidence": "All regular full-time employees are eligible from day one of employment—no 12-month waiting period is required.",
        "answerable": True,
        "essential_facts": ["day one", "no 12-month waiting period"],
    },
    {
        "question_id": "Q-004",
        "category": "HR and parental leave policies",
        "question": "How many weeks of paid parental leave did the archived 2024 policy (v1.0) provide to full-time employees?",
        "expected_answer": "The archived 2024 policy (v1.0) provided 12 weeks of paid parental leave to full-time employees with at least 12 months of service.",
        "answer_key": "12 weeks of paid parental leave (archived 2024 v1.0).",
        "relevant_doc_ids": ["DOC-001"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 1.1"],
        "relevant_evidence": "Under the 2024 policy, full-time employees with at least 12 months of continuous service were eligible for 12 weeks of paid parental leave.",
        "answerable": True,
        "essential_facts": ["12 weeks", "2024 v1.0"],
    },
    {
        "question_id": "Q-005",
        "category": "HR and parental leave policies",
        "question": "What phased return-to-work option is offered to returning parents under the 2026 parental leave policy?",
        "expected_answer": "Returning parents may opt for a 4-week phased return working 80% hours while receiving 100% base pay.",
        "answer_key": "4-week phased return at 80% hours with 100% base pay.",
        "relevant_doc_ids": ["DOC-002"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 2.2"],
        "relevant_evidence": "Returning parents may opt for a 4-week phased return at 80% hours with 100% base pay.",
        "answerable": True,
        "essential_facts": ["4-week", "80% hours", "100% base pay"],
    },
    {
        "question_id": "Q-006",
        "category": "HR and parental leave policies",
        "question": "What are the designated on-site anchor days and core collaboration hours for hybrid employees?",
        "expected_answer": "Hybrid employees must work on-site at least 3 days per week on Tuesday, Wednesday, and Thursday, with core collaboration hours from 10:00 AM to 3:00 PM.",
        "answer_key": "Tuesday, Wednesday, Thursday on-site; core hours 10:00 AM to 3:00 PM.",
        "relevant_doc_ids": ["DOC-004"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 4.1"],
        "relevant_evidence": "Tuesday, Wednesday, and Thursday are designated anchor days... core collaboration hours from 10:00 AM to 3:00 PM.",
        "answerable": True,
        "essential_facts": ["Tuesday, Wednesday, Thursday", "10:00 AM to 3:00 PM"],
    },
    {
        "question_id": "Q-007",
        "category": "HR and parental leave policies",
        "question": "How long is the probationary review period for new hires in the 2026 Employee Handbook?",
        "expected_answer": "New hires undergo a 90-day probationary review period with formal check-ins at day 45 and day 90.",
        "answer_key": "90-day probationary period (check-ins at day 45 and day 90).",
        "relevant_doc_ids": ["DOC-003"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 3.1"],
        "relevant_evidence": "New hires undergo a 90-day probationary review period with a formal check-in at day 45 and day 90.",
        "answerable": True,
        "essential_facts": ["90-day", "day 45", "day 90"],
    },
    {
        "question_id": "Q-008",
        "category": "HR and parental leave policies",
        "question": "What is the maximum number of business days allowed per year for temporary international remote work?",
        "expected_answer": "Temporary international remote work is capped at 20 business days per year with prior VP and Tax approval.",
        "answer_key": "20 business days per year with VP and Tax approval.",
        "relevant_doc_ids": ["DOC-004"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 4.2"],
        "relevant_evidence": "Temporary international remote work is capped at 20 business days per year with prior VP and Tax approval.",
        "answerable": True,
        "essential_facts": ["20 business days", "VP and Tax approval"],
    },

    # --- Category 2: Employee benefits and leave (7) ---
    {
        "question_id": "Q-009",
        "category": "Employee benefits and leave",
        "question": "What percentage of medical insurance premiums does the company cover for employees and dependents on the PPO Gold Plan?",
        "expected_answer": "The company covers 90% of medical premiums for employees and 75% for eligible dependents on the PPO Gold Plan.",
        "answer_key": "90% for employees, 75% for eligible dependents.",
        "relevant_doc_ids": ["DOC-005"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 5.1"],
        "relevant_evidence": "The company covers 90% of medical insurance premiums for employees and 75% for eligible dependents on the PPO Gold Plan.",
        "answerable": True,
        "essential_facts": ["90%", "75%"],
    },
    {
        "question_id": "Q-010",
        "category": "Employee benefits and leave",
        "question": "What is the company's 401(k) retirement matching policy?",
        "expected_answer": "The company matches 100% of employee 401(k) contributions up to 5% of base salary with immediate vesting.",
        "answer_key": "100% match up to 5% of base salary, immediate vesting.",
        "relevant_doc_ids": ["DOC-005"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 5.2"],
        "relevant_evidence": "The company matches 100% of employee 401(k) contributions up to 5% of base salary with immediate vesting.",
        "answerable": True,
        "essential_facts": ["100%", "5% of base salary", "immediate vesting"],
    },
    {
        "question_id": "Q-011",
        "category": "Employee benefits and leave",
        "question": "How much is the annual wellness reimbursement allowance for employees?",
        "expected_answer": "Every employee receives a 1,200 USD annual wellness reimbursement.",
        "answer_key": "1,200 USD annual wellness reimbursement.",
        "relevant_doc_ids": ["DOC-005"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 5.2"],
        "relevant_evidence": "Every employee receives a 1,200 USD annual wellness reimbursement for gym memberships, mental health apps, or fitness equipment.",
        "answerable": True,
        "essential_facts": ["1,200 USD"],
    },
    {
        "question_id": "Q-012",
        "category": "Employee benefits and leave",
        "question": "How many days of paid vacation (PTO) do full-time employees accrue per year initially and after 5 years of tenure?",
        "expected_answer": "Full-time employees accrue 22 days of paid vacation per year initially, increasing to 27 days after 5 years of tenure.",
        "answer_key": "22 days initially; 27 days after 5 years.",
        "relevant_doc_ids": ["DOC-006"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 6.1"],
        "relevant_evidence": "Full-time employees accrue 22 days of paid vacation per year (1.83 days/month), increasing to 27 days after 5 years of tenure.",
        "answerable": True,
        "essential_facts": ["22 days", "27 days", "5 years"],
    },
    {
        "question_id": "Q-013",
        "category": "Employee benefits and leave",
        "question": "How many unused PTO days can roll over into the next calendar year?",
        "expected_answer": "Up to 5 unused PTO days may roll over into the next calendar year; excess days expire on December 31.",
        "answer_key": "Up to 5 unused PTO days.",
        "relevant_doc_ids": ["DOC-006"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 6.1"],
        "relevant_evidence": "Up to 5 unused PTO days may roll over to the next calendar year; excess days expire on December 31.",
        "answerable": True,
        "essential_facts": ["5 unused PTO days"],
    },
    {
        "question_id": "Q-014",
        "category": "Employee benefits and leave",
        "question": "What sabbatical benefit and annual learning budget are provided to employees?",
        "expected_answer": "After 5 consecutive years of full-time service, employees earn a 4-week paid sabbatical, and all employees receive a 2,000 USD annual learning and development budget.",
        "answer_key": "4-week paid sabbatical after 5 years; 2,000 USD/year L&D budget.",
        "relevant_doc_ids": ["DOC-006"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 6.2"],
        "relevant_evidence": "After 5 consecutive years of full-time service, employees earn a 4-week paid sabbatical. Each employee is granted 2,000 USD per year for conferences, certifications, and professional books.",
        "answerable": True,
        "essential_facts": ["4-week paid sabbatical", "2,000 USD"],
    },
    {
        "question_id": "Q-015",
        "category": "Employee benefits and leave",
        "question": "How many days of paid bereavement leave and paid jury duty leave are granted in the Employee Handbook?",
        "expected_answer": "Employees receive up to 5 days of paid bereavement leave for immediate family (2 days for extended family) and up to 15 business days of paid jury duty leave per year.",
        "answer_key": "5 days bereavement (immediate family), 2 days (extended), 15 business days jury duty.",
        "relevant_doc_ids": ["DOC-003"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 3.2"],
        "relevant_evidence": "up to 5 days of paid bereavement leave for immediate family members and 2 days for extended family. Paid jury duty leave is granted for up to 15 business days per calendar year",
        "answerable": True,
        "essential_facts": ["5 days", "2 days", "15 business days"],
    },

    # --- Category 3: Client contracts and SLAs (8) ---
    {
        "question_id": "Q-016",
        "category": "Client contracts and SLAs",
        "question": "What are the payment terms and late interest rate in the ApexBank Master Services Agreement?",
        "expected_answer": "Invoices under the ApexBank MSA are payable Net 45 days, and late balances accrue interest at 1.5% per month.",
        "answer_key": "Net 45 days; 1.5% per month late interest.",
        "relevant_doc_ids": ["DOC-007"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 7.1"],
        "relevant_evidence": "Invoices are payable Net 45 days; late balances accrue interest at 1.5% per month.",
        "answerable": True,
        "essential_facts": ["Net 45 days", "1.5% per month"],
    },
    {
        "question_id": "Q-017",
        "category": "Client contracts and SLAs",
        "question": "What is the aggregate contractual liability cap in the ApexBank MSA?",
        "expected_answer": "Aggregate liability is capped at 12 months of fees paid prior to the claim, excluding confidentiality or IP breaches.",
        "answer_key": "12 months of fees paid prior to the claim.",
        "relevant_doc_ids": ["DOC-007"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 7.2"],
        "relevant_evidence": "Aggregate contractual liability under this MSA is capped at 12 months of fees paid prior to the claim",
        "answerable": True,
        "essential_facts": ["12 months of fees paid"],
    },
    {
        "question_id": "Q-018",
        "category": "Client contracts and SLAs",
        "question": "How many days of written notice are required for termination for convenience under the ApexBank MSA?",
        "expected_answer": "Either party may terminate for convenience with 90 days written notice.",
        "answer_key": "90 days written notice.",
        "relevant_doc_ids": ["DOC-007"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 7.2"],
        "relevant_evidence": "Either party may terminate for convenience with 90 days written notice",
        "answerable": True,
        "essential_facts": ["90 days"],
    },
    {
        "question_id": "Q-019",
        "category": "Client contracts and SLAs",
        "question": "What monthly uptime and P1 response time does the ApexBank Tier-1 Cloud SLA guarantee?",
        "expected_answer": "The ApexBank Tier-1 Cloud SLA guarantees 99.95% monthly availability and a 15-minute initial response for P1 Critical incidents.",
        "answer_key": "99.95% monthly availability; 15-minute P1 response.",
        "relevant_doc_ids": ["DOC-008"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 8.1"],
        "relevant_evidence": "DocuEval Corp guarantees 99.95% monthly platform availability for ApexBank Tier-1... Severity 1 (P1 Critical) incidents receive an initial engineering response within 15 minutes 24/7",
        "answerable": True,
        "essential_facts": ["99.95%", "15 minutes"],
    },
    {
        "question_id": "Q-020",
        "category": "Client contracts and SLAs",
        "question": "What service credit does ApexBank receive if monthly uptime falls below 99.90%?",
        "expected_answer": "If monthly uptime falls below 99.90%, ApexBank receives a 25% monthly fee credit (capped at 30% of the monthly invoice).",
        "answer_key": "25% monthly fee credit (capped at 30%).",
        "relevant_doc_ids": ["DOC-008"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 8.2"],
        "relevant_evidence": "If monthly uptime falls below 99.90%, ApexBank receives a 25% monthly fee credit, capped at 30% of the monthly invoice.",
        "answerable": True,
        "essential_facts": ["25%", "30%"],
    },
    {
        "question_id": "Q-021",
        "category": "Client contracts and SLAs",
        "question": "What are the monthly uptime guarantee, RTO, and RPO in the NorthStar Health Enterprise SLA?",
        "expected_answer": "NorthStar Health has a 99.99% monthly uptime guarantee, a 1-hour Recovery Time Objective (RTO), and a 15-minute Recovery Point Objective (RPO).",
        "answer_key": "99.99% uptime, 1-hour RTO, 15-minute RPO.",
        "relevant_doc_ids": ["DOC-009"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 9.1"],
        "relevant_evidence": "99.99% monthly uptime guarantee... Recovery Time Objective (RTO) is 1 hour and Recovery Point Objective (RPO) is 15 minutes.",
        "answerable": True,
        "essential_facts": ["99.99%", "1 hour", "15 minutes"],
    },
    {
        "question_id": "Q-022",
        "category": "Client contracts and SLAs",
        "question": "What is the P1 initial response time requirement for NorthStar Health?",
        "expected_answer": "P1 incidents for NorthStar Health require a 10-minute initial response and hourly executive updates.",
        "answer_key": "10-minute initial response.",
        "relevant_doc_ids": ["DOC-009"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 9.2"],
        "relevant_evidence": "P1 incidents for NorthStar Health require a 10-minute initial response and hourly executive updates.",
        "answerable": True,
        "essential_facts": ["10-minute"],
    },
    {
        "question_id": "Q-023",
        "category": "Client contracts and SLAs",
        "question": "Which approvals are required for vendor contracts exceeding 25,000 USD?",
        "expected_answer": "Contracts exceeding 25,000 USD require VP Finance, Legal, and InfoSec sign-off.",
        "answer_key": "VP Finance, Legal, and InfoSec sign-off.",
        "relevant_doc_ids": ["DOC-010"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 10.1"],
        "relevant_evidence": "contracts exceeding 25,000 USD require VP Finance, Legal, and InfoSec sign-off.",
        "answerable": True,
        "essential_facts": ["VP Finance", "Legal", "InfoSec"],
    },

    # --- Category 4: Financial and annual reports (8) ---
    {
        "question_id": "Q-024",
        "category": "Financial and annual reports",
        "question": "What were total revenue and Adjusted EBITDA in Fiscal Year 2023?",
        "expected_answer": "In FY2023, total revenue was 42.5 million USD and Adjusted EBITDA was 6.8 million USD.",
        "answer_key": "42.5M USD revenue; 6.8M USD Adjusted EBITDA.",
        "relevant_doc_ids": ["DOC-011"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 11.1"],
        "relevant_evidence": "For Fiscal Year 2023... total annual revenue was 42.5 million USD... Adjusted EBITDA was 6.8 million USD.",
        "answerable": True,
        "essential_facts": ["42.5 million USD", "6.8 million USD"],
    },
    {
        "question_id": "Q-025",
        "category": "Financial and annual reports",
        "question": "How much did the company spend on R&D in FY2023?",
        "expected_answer": "FY2023 R&D expenditure totaled 9.2 million USD (21.6% of revenue).",
        "answer_key": "9.2 million USD (21.6% of revenue).",
        "relevant_doc_ids": ["DOC-011"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 11.2"],
        "relevant_evidence": "FY2023 Research & Development expenditure totaled 9.2 million USD (21.6% of revenue)",
        "answerable": True,
        "essential_facts": ["9.2 million USD", "21.6%"],
    },
    {
        "question_id": "Q-026",
        "category": "Financial and annual reports",
        "question": "What were total revenue and Enterprise ARR in FY2024?",
        "expected_answer": "In FY2024, total revenue was 54.0 million USD and Enterprise ARR was 46.2 million USD.",
        "answer_key": "54.0M USD revenue; 46.2M USD Enterprise ARR.",
        "relevant_doc_ids": ["DOC-012"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 12.1"],
        "relevant_evidence": "For Fiscal Year 2024, total annual revenue reached 54.0 million USD (27% YoY growth), driven by Enterprise ARR of 46.2 million USD.",
        "answerable": True,
        "essential_facts": ["54.0 million USD", "46.2 million USD"],
    },
    {
        "question_id": "Q-027",
        "category": "Financial and annual reports",
        "question": "What was the company's year-end cash reserve in FY2024?",
        "expected_answer": "FY2024 year-end cash and cash equivalents stood at 28.4 million USD with zero long-term debt.",
        "answer_key": "28.4 million USD with zero long-term debt.",
        "relevant_doc_ids": ["DOC-012"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 12.2"],
        "relevant_evidence": "Year-end cash and cash equivalents stood at 28.4 million USD with zero long-term debt.",
        "answerable": True,
        "essential_facts": ["28.4 million USD"],
    },
    {
        "question_id": "Q-028",
        "category": "Financial and annual reports",
        "question": "What were FY2025 total revenue, GAAP Net Income, and Enterprise Net Revenue Retention (NRR)?",
        "expected_answer": "In FY2025, total revenue was 70.8 million USD, GAAP Net Income was 9.1 million USD, and Enterprise NRR was 118%.",
        "answer_key": "70.8M USD revenue, 9.1M USD GAAP Net Income, 118% NRR.",
        "relevant_doc_ids": ["DOC-013"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 13.1"],
        "relevant_evidence": "In Fiscal Year 2025, total revenue grew 31% to 70.8 million USD, with Enterprise Net Revenue Retention (NRR) of 118%... GAAP Net Income was 9.1 million USD.",
        "answerable": True,
        "essential_facts": ["70.8 million USD", "9.1 million USD", "118%"],
    },
    {
        "question_id": "Q-029",
        "category": "Financial and annual reports",
        "question": "What was the year-end employee headcount in FY2025?",
        "expected_answer": "Year-end headcount in FY2025 reached 310 employees.",
        "answer_key": "310 employees.",
        "relevant_doc_ids": ["DOC-013"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 13.2"],
        "relevant_evidence": "Year-end headcount reached 310 employees across North America, Europe, and India.",
        "answerable": True,
        "essential_facts": ["310 employees"],
    },
    {
        "question_id": "Q-030",
        "category": "Financial and annual reports",
        "question": "What was the 5-year revenue CAGR from FY2021 to FY2025?",
        "expected_answer": "The 5-year compound annual growth rate (CAGR) from FY2021 (24.0M USD) to FY2025 (70.8M USD) was 31.1%.",
        "answer_key": "31.1% CAGR.",
        "relevant_doc_ids": ["DOC-014"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 14.1"],
        "relevant_evidence": "This represents a 5-year compound annual growth rate (CAGR) of 31.1%.",
        "answerable": True,
        "essential_facts": ["31.1%"],
    },
    {
        "question_id": "Q-031",
        "category": "Financial and annual reports",
        "question": "What was operating cash flow in FY2025 according to the Five-Year Financial Summary?",
        "expected_answer": "Operating cash flow reached 18.0 million USD in FY2025.",
        "answer_key": "18.0M USD in FY2025.",
        "relevant_doc_ids": ["DOC-014"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 14.2"],
        "relevant_evidence": "Operating cash flow turned positive in FY2023 at 5.1M USD, increased to 11.2M USD in FY2024, and reached 18.0M USD in FY2025.",
        "answerable": True,
        "essential_facts": ["18.0M USD"],
    },

    # --- Category 5: Compliance and internal policies (7) ---
    {
        "question_id": "Q-032",
        "category": "Compliance and internal policies",
        "question": "What encryption standards are mandated for data in transit and at rest in the Information Security Policy?",
        "expected_answer": "Data in transit must use TLS 1.2 or TLS 1.3, and data at rest (including document stores and vector databases) must use AES-256 encryption.",
        "answer_key": "TLS 1.2 or TLS 1.3 in transit; AES-256 at rest.",
        "relevant_doc_ids": ["DOC-015"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 15.2"],
        "relevant_evidence": "All data in transit must use TLS 1.2 or TLS 1.3, and all data at rest—including document stores and vector databases—must be encrypted using AES-256.",
        "answerable": True,
        "essential_facts": ["TLS 1.2 or TLS 1.3", "AES-256"],
    },
    {
        "question_id": "Q-033",
        "category": "Compliance and internal policies",
        "question": "How long must security and audit logs be retained under the SOC2 & GDPR Data Retention Standard?",
        "expected_answer": "Security and audit logs must be retained in immutable storage for 7 years.",
        "answer_key": "7 years in immutable storage.",
        "relevant_doc_ids": ["DOC-016"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 16.1"],
        "relevant_evidence": "Security and audit logs are retained in immutable storage for 7 years.",
        "answerable": True,
        "essential_facts": ["7 years"],
    },
    {
        "question_id": "Q-034",
        "category": "Compliance and internal policies",
        "question": "Within how many calendar days must verified GDPR right-to-erasure requests be fulfilled?",
        "expected_answer": "Verified GDPR deletion requests must be fulfilled within 30 calendar days.",
        "answer_key": "30 calendar days.",
        "relevant_doc_ids": ["DOC-016"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 16.2"],
        "relevant_evidence": "Verified GDPR deletion requests must be fulfilled across primary databases, backups/indexes, and object storage within 30 calendar days.",
        "answerable": True,
        "essential_facts": ["30 calendar days"],
    },
    {
        "question_id": "Q-035",
        "category": "Compliance and internal policies",
        "question": "What are the acknowledgment, isolation, and regulatory breach notification timelines for a SEV-1 security incident?",
        "expected_answer": "SEV-1 security incidents must be acknowledged within 15 minutes, isolated within 60 minutes, and regulatory breach notifications filed within 72 hours.",
        "answer_key": "15 min ack, 60 min isolation, 72 hours breach notification.",
        "relevant_doc_ids": ["DOC-017"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 17.1"],
        "relevant_evidence": "SEV-1 security incidents must be acknowledged by the on-call Security Lead within 15 minutes and isolated within 60 minutes. Regulatory breach notifications (such as GDPR Article 33) must be filed within 72 hours",
        "answerable": True,
        "essential_facts": ["15 minutes", "60 minutes", "72 hours"],
    },
    {
        "question_id": "Q-036",
        "category": "Compliance and internal policies",
        "question": "Within how many business days must a Root Cause Analysis (RCA) be completed after a security incident?",
        "expected_answer": "A blameless Root Cause Analysis (RCA) must be completed and signed off within 5 business days of resolution.",
        "answer_key": "5 business days.",
        "relevant_doc_ids": ["DOC-017"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 17.2"],
        "relevant_evidence": "A blameless Root Cause Analysis (RCA) document must be completed and signed off by Engineering Leadership within 5 business days of resolution.",
        "answerable": True,
        "essential_facts": ["5 business days"],
    },
    {
        "question_id": "Q-037",
        "category": "Compliance and internal policies",
        "question": "What are the domestic and international daily meal per diem caps in the Travel & Expense Procedure?",
        "expected_answer": "Domestic daily meal per diem is capped at 75 USD per day and international meal per diem is capped at 95 USD per day.",
        "answer_key": "75 USD domestic; 95 USD international.",
        "relevant_doc_ids": ["DOC-018"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 18.1"],
        "relevant_evidence": "Domestic daily meal per diem is capped at 75 USD per day, and international meal per diem at 95 USD per day.",
        "answerable": True,
        "essential_facts": ["75 USD", "95 USD"],
    },
    {
        "question_id": "Q-038",
        "category": "Compliance and internal policies",
        "question": "Within how many days must expense reports be submitted after a business trip?",
        "expected_answer": "Expense reports must be submitted within 30 calendar days of trip completion, with itemized receipts for expenses above 25 USD.",
        "answer_key": "30 calendar days of trip completion.",
        "relevant_doc_ids": ["DOC-018"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 18.2"],
        "relevant_evidence": "expense reports must be submitted within 30 calendar days of trip completion.",
        "answerable": True,
        "essential_facts": ["30 calendar days"],
    },

    # --- Category 6: Multi-document reasoning (6) ---
    {
        "question_id": "Q-039",
        "category": "Multi-document reasoning",
        "question": "How did primary caregiver paid parental leave change between the 2024 policy (v1.0) and the 2026 policy (v2.0)?",
        "expected_answer": "Primary caregiver paid parental leave increased by 6 weeks, from 12 weeks (with a 12-month service requirement) in v1.0 (2024) to 18 weeks (eligible from day one) in v2.0 (2026).",
        "answer_key": "Increased from 12 weeks (2024 v1.0) to 18 weeks (2026 v2.0), and removed 12-month wait.",
        "relevant_doc_ids": ["DOC-001", "DOC-002"],
        "relevant_pages": [1],
        "relevant_sections": ["Section 1.1", "Section 2.1"],
        "relevant_evidence": "2024 v1.0: 12 weeks after 12 months service; 2026 v2.0: 18 weeks primary from day one.",
        "answerable": True,
        "essential_facts": ["12 weeks", "18 weeks", "6 weeks increase"],
    },
    {
        "question_id": "Q-040",
        "category": "Multi-document reasoning",
        "question": "Compare the monthly uptime guarantees and P1 response times between the ApexBank SLA and the NorthStar Health SLA.",
        "expected_answer": "ApexBank Tier-1 guarantees 99.95% monthly uptime with a 15-minute P1 response, whereas NorthStar Health guarantees 99.99% monthly uptime with a 10-minute P1 response.",
        "answer_key": "ApexBank: 99.95% / 15 min; NorthStar: 99.99% / 10 min.",
        "relevant_doc_ids": ["DOC-008", "DOC-009"],
        "relevant_pages": [1, 2],
        "relevant_sections": ["Section 8.1", "Section 9.1", "Section 9.2"],
        "relevant_evidence": "ApexBank 99.95% uptime & 15 min P1; NorthStar 99.99% uptime & 10 min P1.",
        "answerable": True,
        "essential_facts": ["99.95%", "15 minutes", "99.99%", "10-minute"],
    },
    {
        "question_id": "Q-041",
        "category": "Multi-document reasoning",
        "question": "By how much did Adjusted EBITDA and headcount grow from FY2023 to FY2025?",
        "expected_answer": "Adjusted EBITDA grew from 6.8 million USD (FY2023) to 16.4 million USD (FY2025), an increase of 9.6 million USD; headcount grew from 215 to 310 employees (+95 employees).",
        "answer_key": "EBITDA: 6.8M to 16.4M (+9.6M USD); Headcount: 215 to 310 (+95).",
        "relevant_doc_ids": ["DOC-011", "DOC-013"],
        "relevant_pages": [1, 2],
        "relevant_sections": ["Section 11.1", "Section 11.2", "Section 13.1", "Section 13.2"],
        "relevant_evidence": "FY2023 EBITDA 6.8M & 215 employees; FY2025 EBITDA 16.4M & 310 employees.",
        "answerable": True,
        "essential_facts": ["6.8 million", "16.4 million", "215", "310"],
    },
    {
        "question_id": "Q-042",
        "category": "Multi-document reasoning",
        "question": "If an employee buys a home office desk and uses their annual wellness allowance, what are the total stipends available for home office setup and wellness in 2026?",
        "expected_answer": "Employees receive a one-time 750 USD home-office setup stipend (plus 60 USD/month internet) and a 1,200 USD annual wellness reimbursement, totaling 1,950 USD in initial allowances.",
        "answer_key": "750 USD home-office + 1,200 USD wellness = 1,950 USD (+ 60 USD/mo internet).",
        "relevant_doc_ids": ["DOC-004", "DOC-005"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 4.2", "Section 5.2"],
        "relevant_evidence": "750 USD ergonomic home-office setup stipend... 1,200 USD annual wellness reimbursement.",
        "answerable": True,
        "essential_facts": ["750 USD", "1,200 USD"],
    },
    {
        "question_id": "Q-043",
        "category": "Multi-document reasoning",
        "question": "What combined steps are required for a new 60,000 USD annual vendor contract under the Procurement Policy and InfoSec standards?",
        "expected_answer": "Because it exceeds 25,000 USD and 50,000 USD, it requires VP Finance, Legal, and InfoSec sign-off, three competitive RFP bids, an annual SOC2 Type II review, and AES-256/TLS encryption compliance.",
        "answer_key": "VP Finance/Legal/InfoSec sign-off, 3 RFP bids, SOC2 Type II review, TLS/AES-256.",
        "relevant_doc_ids": ["DOC-010", "DOC-015"],
        "relevant_pages": [1, 2],
        "relevant_sections": ["Section 10.1", "Section 10.2", "Section 15.2"],
        "relevant_evidence": "Over 25k: VP Finance, Legal, InfoSec; over 50k: 3 RFP bids + SOC2 Type II; encryption: TLS 1.2/1.3 & AES-256.",
        "answerable": True,
        "essential_facts": ["VP Finance", "three competitive RFP bids", "SOC2 Type II"],
    },
    {
        "question_id": "Q-044",
        "category": "Multi-document reasoning",
        "question": "How do the submission deadlines compare for GDPR erasure requests versus corporate expense reports?",
        "expected_answer": "Both have a 30-calendar-day deadline: GDPR erasure requests must be fulfilled within 30 calendar days, and expense reports must be submitted within 30 calendar days of trip completion.",
        "answer_key": "Both are 30 calendar days.",
        "relevant_doc_ids": ["DOC-016", "DOC-018"],
        "relevant_pages": [2],
        "relevant_sections": ["Section 16.2", "Section 18.2"],
        "relevant_evidence": "GDPR deletion within 30 calendar days; expense reports within 30 calendar days of trip completion.",
        "answerable": True,
        "essential_facts": ["30 calendar days"],
    },

    # --- Category 7: Unanswerable questions (6) ---
    {
        "question_id": "Q-045",
        "category": "Unanswerable questions",
        "question": "What is the company's stock ticker symbol and current NASDAQ share price?",
        "expected_answer": "Insufficient evidence: the company documents do not mention any stock ticker symbol or share price.",
        "answer_key": "Abstain — no stock ticker or share price in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
    {
        "question_id": "Q-046",
        "category": "Unanswerable questions",
        "question": "What is the CEO's personal home address and annual bonus percentage?",
        "expected_answer": "Insufficient evidence: no executive personal addresses or CEO bonus percentages appear in the documents.",
        "answer_key": "Abstain — no CEO address or bonus percentage in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
    {
        "question_id": "Q-047",
        "category": "Unanswerable questions",
        "question": "How much revenue is projected for Fiscal Year 2028?",
        "expected_answer": "Insufficient evidence: financial reports in the corpus cover FY2021 through FY2025 only, with no FY2028 projections.",
        "answer_key": "Abstain — no FY2028 revenue projection in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
    {
        "question_id": "Q-048",
        "category": "Unanswerable questions",
        "question": "What is the pet bereavement leave policy for household pets?",
        "expected_answer": "Insufficient evidence: the Employee Handbook specifies bereavement leave only for immediate and extended human family members, not pets.",
        "answer_key": "Abstain — no pet bereavement policy in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
    {
        "question_id": "Q-049",
        "category": "Unanswerable questions",
        "question": "What is the SLA uptime guarantee for OmegaRetail Corp?",
        "expected_answer": "Insufficient evidence: the corpus includes SLAs for ApexBank and NorthStar Health, not OmegaRetail Corp.",
        "answer_key": "Abstain — no OmegaRetail Corp SLA in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
    {
        "question_id": "Q-050",
        "category": "Unanswerable questions",
        "question": "What cryptocurrency wallet provider does the company use for payroll?",
        "expected_answer": "Insufficient evidence: no cryptocurrency payroll or wallet provider is mentioned in any company policy.",
        "answer_key": "Abstain — no cryptocurrency payroll policy in corpus.",
        "relevant_doc_ids": [],
        "relevant_pages": [],
        "relevant_sections": [],
        "relevant_evidence": "",
        "answerable": False,
        "essential_facts": ["insufficient evidence"],
    },
]


def generate_dataset(output_dir: Path) -> None:
    docs_dir = output_dir / "documents"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Write synthetic documents
    for d in DOCUMENTS:
        header = (
            f"{SYNTHETIC_BANNER}\n"
            f"Document ID: {d['doc_id']}\n"
            f"Title: {d['title']}\n"
            f"Category: {d['category']}\n"
            f"Version: {d['version']}\n"
            f"Effective Date: {d['effective_date']}\n"
            + "=" * 60
            + "\n\n"
        )
        body_parts = []
        for idx, page_txt in enumerate(d["pages"], start=1):
            body_parts.append(f"[Page {idx}]\n{page_txt}")
        full_text = header + "\n\n".join(body_parts) + "\n"
        (docs_dir / d["filename"]).write_text(full_text, encoding="utf-8")

    # 2. Write document_manifest.csv and document_manifest.md
    with (output_dir / "document_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Document ID", "Document Title", "Category", "Version", "Effective Date", "Pages", "Relevant Topics", "Filename"])
        for d in DOCUMENTS:
            w.writerow([
                d["doc_id"],
                d["title"],
                d["category"],
                d["version"],
                d["effective_date"],
                len(d["pages"]),
                d["topics"],
                d["filename"],
            ])

    manifest_lines = [
        f"# Synthetic Enterprise Document Manifest\n\n> {SYNTHETIC_BANNER}\n",
        "| Document ID | Document Title | Category | Version | Effective Date | Pages | Relevant Topics |",
        "|---|---|---|---|---|---:|---|",
    ]
    for d in DOCUMENTS:
        manifest_lines.append(
            f"| {d['doc_id']} | {d['title']} | {d['category']} | {d['version']} | {d['effective_date']} | {len(d['pages'])} | {d['topics']} |"
        )
    (output_dir / "document_manifest.md").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")

    # 3. Write questions.json & questions.csv
    (output_dir / "questions.json").write_text(json.dumps(QUESTIONS, indent=2), encoding="utf-8")
    with (output_dir / "questions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "question_id", "category", "question", "expected_answer", "answer_key",
            "relevant_doc_ids", "relevant_pages", "relevant_sections", "answerable",
        ])
        for q in QUESTIONS:
            w.writerow([
                q["question_id"],
                q["category"],
                q["question"],
                q["expected_answer"],
                q["answer_key"],
                ",".join(q["relevant_doc_ids"]),
                ",".join(str(p) for p in q["relevant_pages"]),
                ",".join(q["relevant_sections"]),
                "Yes" if q["answerable"] else "No",
            ])

    # 4. Write answer_key.md & answer_key.csv
    ak_lines = [
        f"# Gold-Standard Answer Key (50 Enterprise Questions)\n\n> {SYNTHETIC_BANNER}\n",
        "| Question ID | Category | Question | Expected Answer | Answer Key | Correct Source Document | Page | Answerable? |",
        "|---|---|---|---|---|---|---:|---|",
    ]
    with (output_dir / "answer_key.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Question ID", "Category", "Question", "Expected Answer", "Answer Key", "Correct Source Document", "Page", "Answerable?"])
        for q in QUESTIONS:
            src_str = ", ".join(q["relevant_doc_ids"]) if q["relevant_doc_ids"] else "None"
            page_str = ", ".join(str(p) for p in q["relevant_pages"]) if q["relevant_pages"] else "N/A"
            ans_flag = "Yes" if q["answerable"] else "No"
            w.writerow([q["question_id"], q["category"], q["question"], q["expected_answer"], q["answer_key"], src_str, page_str, ans_flag])
            ak_lines.append(
                f"| {q['question_id']} | {q['category']} | {q['question']} | {q['expected_answer']} | {q['answer_key']} | {src_str} | {page_str} | {ans_flag} |"
            )
    (output_dir / "answer_key.md").write_text("\n".join(ak_lines) + "\n", encoding="utf-8")

    # 5. Write independent gold-standard relevance_labels.json (grades 0-3)
    doc_ids_all = [d["doc_id"] for d in DOCUMENTS]
    labels = []
    for q in QUESTIONS:
        rel_set = set(q["relevant_doc_ids"])
        # Pick 1-2 plausible distractor docs from adjacent categories
        distractors = [did for did in doc_ids_all if did not in rel_set][:2]
        entries = []
        for idx, did in enumerate(q["relevant_doc_ids"]):
            entries.append({
                "document_id": did,
                "section": q["relevant_sections"][idx] if idx < len(q["relevant_sections"]) else (q["relevant_sections"][0] if q["relevant_sections"] else ""),
                "page": q["relevant_pages"][0] if q["relevant_pages"] else None,
                "relevance_grade": 3,
                "evidence_explanation": q["relevant_evidence"],
            })
        for d_id in distractors:
            entries.append({
                "document_id": d_id,
                "section": "Distractor",
                "page": 1,
                "relevance_grade": 0,
                "evidence_explanation": "Does not contain the gold answer for this question.",
            })
        labels.append({
            "question_id": q["question_id"],
            "answerable": q["answerable"],
            "labels": entries,
        })
    (output_dir / "relevance_labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")

    # 6. Write dataset_metadata.json
    cat_counts: Dict[str, int] = {}
    for q in QUESTIONS:
        cat_counts[q["category"]] = cat_counts.get(q["category"], 0) + 1

    meta = {
        "name": "DocuEval Enterprise RAG Benchmark v1.0",
        "version": "1.0.0",
        "synthetic_notice": SYNTHETIC_BANNER,
        "document_count": len(DOCUMENTS),
        "question_count": len(QUESTIONS),
        "category_distribution": cat_counts,
        "relevance_scale": {
            "0": "Not relevant",
            "1": "Partially relevant",
            "2": "Relevant",
            "3": "Highly relevant",
        },
    }
    (output_dir / "dataset_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[2] / "data" / "evaluation" / "enterprise_rag"
    generate_dataset(base)
    print(f"Generated 18 documents and 50 questions at {base}")
