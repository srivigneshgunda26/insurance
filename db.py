# ==============================================================================
# Insurance Recommendation System Static & SQLite Persistent Database
# Seedes real Indian insurance policies and FAQs into a local SQLite database,
# then dynamically builds the INSURANCE_DB variable for app integration.
# ==============================================================================

import sqlite3
import json
import os

DB_FILE = 'insurance.db'

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# --- STATIC DATA DEFINITIONS FOR FIRST-TIME SEEDING ---
STATIC_POLICIES = [
    # --- HEALTH INSURANCE (Real Indian Policies) ---
    {
        "id": "health-hdfc-optima",
        "provider": "HDFC Ergo General",
        "name": "HDFC Ergo Optima Secure",
        "type": "health",
        "premium": 1200,  # Monthly base premium in INR
        "coverageLimit": 1000000,  # Sum Insured in INR (10 Lakhs)
        "deductible": 0,  # Zero deductible standard
        "waitingPeriod": "36 Months for pre-existing conditions",
        "claimRatio": "98.4%",
        "coPay": "No co-payment",
        "features": [
            "Optima Secure benefits: Double cover from day one at no extra cost",
            "Unlimited restore of sum insured for unrelated illnesses",
            "No capping on room rent or ICU charges",
            "Pre and post hospitalization covered up to 60/180 days respectively"
        ],
        "inclusions": [
            "In-patient hospitalization expenses fully covered",
            "Road ambulance charges covered up to actual costs",
            "All day-care procedures covered up to 100%"
        ],
        "exclusions": [
            "Cosmetic surgeries unless necessitated due to accident",
            "Obesity and weight control treatments",
            "Self-inflicted injuries or suicide attempts"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMax": 5000000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMax": 5
        }
    },
    {
        "id": "health-star-comprehensive",
        "provider": "Star Health & Allied",
        "name": "Star Health Comprehensive",
        "type": "health",
        "premium": 1650,
        "coverageLimit": 1500000,  # 15 Lakhs
        "deductible": 0,
        "waitingPeriod": "36 Months for pre-existing conditions",
        "claimRatio": "97.1%",
        "coPay": "No co-payment",
        "features": [
            "Dental and Ophthalmic treatment covered under out-patient benefits",
            "Hospital cash benefit add-on included",
            "Air ambulance coverage up to ₹2.5 Lakhs per event",
            "Free annual health checkup for all insured members"
        ],
        "inclusions": [
            "Single standard AC room rent covered",
            "Pre-natal and post-natal maternity covers up to ₹1 Lakh",
            "Organ donor expenses covered fully"
        ],
        "exclusions": [
            "Aesthetic dental procedures",
            "Experimental or unproven clinical treatments",
            "Rehabilitation and respite care costs"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 300000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMax": 6
        }
    },
    {
        "id": "health-care-basic",
        "provider": "Care Health Insurance",
        "name": "Care Health Care Plan",
        "type": "health",
        "premium": 950,
        "coverageLimit": 700000,  # 7 Lakhs
        "deductible": 0,
        "waitingPeriod": "24 Months for pre-existing conditions",
        "claimRatio": "95.2%",
        "coPay": "10% co-payment for age 61+",
        "features": [
            "Alternative medicine coverage (AYUSH treatments) up to 100%",
            "Automatic recharge of sum insured on exhaustion",
            "No-claim bonus up to 150% of sum insured",
            "Daily allowance during hospitalization up to ₹2,000"
        ],
        "inclusions": [
            "ICU charges and room rent up to 1% and 2% daily sum insured",
            "Domiciliary hospitalization covered up to 10%",
            "Free annual health assessment"
        ],
        "exclusions": [
            "Congenital external diseases or anomalies",
            "Addiction rehabilitation treatments (alcohol/drug abuse)",
            "Refractive error correction under 7.5 dioptres"
        ],
        "suitabilityRules": {
            "ageMax": 60,
            "incomeMax": 1500000,
            "riskAllowed": ["low", "medium"],
            "dependentsMax": 4
        }
    },
    # --- LIFE INSURANCE (Real Indian Term Policies) ---
    {
        "id": "life-hdfc-click",
        "provider": "HDFC Life",
        "name": "HDFC Life Click 2 Protect Super",
        "type": "life",
        "premium": 850,
        "coverageLimit": 10000000,  # 1 Crore
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "99.3%",
        "coPay": "Not applicable",
        "features": [
            "High sum insured for very low premium rates",
            "Critical illness rider options (covers 36 illnesses)",
            "Terminal illness benefit paid out immediately on diagnosis",
            "Waiver of premium in case of permanent total disability"
        ],
        "inclusions": [
            "Full death benefit paid to nominee in lump sum or monthly annuity",
            "Accidental death double payout option rider",
            "Return of premium option: Get premiums back on maturity"
        ],
        "exclusions": [
            "Suicide within the first 12 months of policy issuance",
            "Death due to active participation in military warfare",
            "Aviation sports or uncertified extreme adventure activities"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 300000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMin": 1
        }
    },
    {
        "id": "life-icici-iprotect",
        "provider": "ICICI Prudential Life",
        "name": "ICICI Pru iProtect Smart",
        "type": "life",
        "premium": 800,
        "coverageLimit": 10000000,  # 1 Crore
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "97.8%",
        "coPay": "Not applicable",
        "features": [
            "Option to choose critical illness, accidental death, and disability covers",
            "Special premium rates for non-tobacco users",
            "Flexible payout options: Lump sum, income, or increasing income",
            "Coverage available up to age 85"
        ],
        "inclusions": [
            "Tax benefits under Section 80C and 10(10D) of Income Tax Act",
            "Accidental death benefit rider pays up to additional ₹2 Crores",
            "Immediate cash payout of ₹2 Lakhs upon terminal diagnosis"
        ],
        "exclusions": [
            "Suicide within 12 months of policy risk commencement",
            "Death resulting from self-inflicted injuries or substance abuse",
            "War or acts of foreign aggression"
        ],
        "suitabilityRules": {
            "ageMax": 60,
            "incomeMin": 400000,
            "riskAllowed": ["low", "medium"],
            "dependentsMin": 1
        }
    },
    {
        "id": "life-lic-tech",
        "provider": "Life Insurance Corp of India",
        "name": "LIC Tech Term",
        "type": "life",
        "premium": 1050,
        "coverageLimit": 10000000,  # 1 Crore
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "98.6%",
        "coPay": "Not applicable",
        "features": [
            "Highly trusted state-backed sovereign guarantee security",
            "Double sum insured for accidental death benefit option",
            "Special premium discounts for female lives",
            "No intermediaries: Online pure term plan with direct processing"
        ],
        "inclusions": [
            "Tax-free lump sum payout to legal heirs under Section 10(10D)",
            "Grace period of 30 days for premium payments",
            "Option to pay premiums in single, regular, or limited modes"
        ],
        "exclusions": [
            "Suicide within 12 months of policy issuance",
            "Death from participation in civil riots or illegal actions",
            "Death from military actions"
        ],
        "suitabilityRules": {
            "ageMax": 55,
            "incomeMin": 350000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMin": 1
        }
    },
    # --- VEHICLE INSURANCE (Real Indian Policies) ---
    {
        "id": "vehicle-bajaj-allianz",
        "provider": "Bajaj Allianz General",
        "name": "Bajaj Allianz Car Comprehensive",
        "type": "vehicle",
        "premium": 500,
        "coverageLimit": 500000,  # Insured Declared Value (IDV) 5 Lakhs
        "deductible": 1000,  # Compulsory deductible INR
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "98.2%",
        "coPay": "Not applicable",
        "features": [
            "Own-damage protection + Compulsory Third-party liability cover",
            "Zero depreciation add-on available (full bumper-to-bumper repairs)",
            "24/7 Roadside assistance (tow, flat tire, minor mechanical, lock-out)",
            "Cashless claim repairs in over 4,000+ partner network garages in India"
        ],
        "inclusions": [
            "Loss or damage to vehicle due to fire, self-ignition, or lightning",
            "Natural calamities (earthquake, flood, storm, landslide) fully covered",
            "Burglary, housebreaking, or theft of the insured vehicle"
        ],
        "exclusions": [
            "Normal wear and tear and aging of mechanical or electrical parts",
            "Driving without a valid driving license or under influence of alcohol",
            "Damage to tires/tubes unless vehicle is damaged in the same accident"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium", "high"]
        }
    },
    {
        "id": "vehicle-tata-aig",
        "provider": "Tata AIG General",
        "name": "Tata AIG AutoSecure Comprehensive",
        "type": "vehicle",
        "premium": 450,
        "coverageLimit": 450000,  # 4.5 Lakhs
        "deductible": 1500,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "97.5%",
        "coPay": "Not applicable",
        "features": [
            "Engine secure cover: Protects against water hydrostatic lock",
            "Consumables cover (oil, filters, coolants, nuts and bolts fully covered)",
            "Key replacement benefit up to ₹10,000",
            "Emergency hotel accommodation allowance if stranded away from home"
        ],
        "inclusions": [
            "Accidental external damages to the vehicle body",
            "Third-party bodily injury liability (unlimited cover legally)",
            "Third-party property damages covered up to ₹7.5 Lakhs"
        ],
        "exclusions": [
            "Consequential damage to engine due to driver cranking a submerged car",
            "Commercial usage of private registered vehicles",
            "Depreciation on plastic/rubber components unless zero-dep rider is active"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium"]
        }
    },
    {
        "id": "vehicle-icici-lombard",
        "provider": "ICICI Lombard General",
        "name": "ICICI Lombard Motor Insurance",
        "type": "vehicle",
        "premium": 550,
        "coverageLimit": 600000,  # 6 Lakhs
        "deductible": 1200,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "97.3%",
        "coPay": "Not applicable",
        "features": [
            "Personal accident cover for owner-driver up to ₹15 Lakhs included",
            "No Claim Bonus (NCB) protection rider",
            "InstaSpect: Mobile-app based self-survey for lightning fast claim approval",
            "Return to Invoice add-on (reimburses full showroom price on total theft)"
        ],
        "inclusions": [
            "Damage in transit by road, rail, inland waterway, or elevator",
            "Malicious acts, riots, strikes, or terrorist activities",
            "Towing charges covered up to ₹1,500 to nearest network garage"
        ],
        "exclusions": [
            "Vehicles driven by unlicensed drivers",
            "Damage occurring outside India",
            "Mechanical breakdown, wear and tear, or electrical failures"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium", "high"]
        }
    },
    # --- HEALTH INSURANCE (Additional Policies) ---
    {
        "id": "health-niva-bupa-reassure",
        "provider": "Niva Bupa Health Insurance",
        "name": "Niva Bupa ReAssure 2.0 Platinum",
        "type": "health",
        "premium": 1150,
        "coverageLimit": 1000000,
        "deductible": 0,
        "waitingPeriod": "36 Months for pre-existing conditions",
        "claimRatio": "96.5%",
        "coPay": "No co-payment",
        "features": [
            "ReAssure Forever: Unlimited restorations for the same or different illnesses",
            "Lock the premium: Pay the same premium until a claim is made",
            "Booster Benefit: Doubles the sum insured in 2 claim-free years",
            "Direct cashless processing within 30 minutes at network hospitals"
        ],
        "inclusions": [
            "Modern treatments and robotic surgeries covered up to 100%",
            "Alternative treatments (AYUSH) covered fully",
            "Organ donor hospitalization expenses fully covered"
        ],
        "exclusions": [
            "Treatment for voluntary gender reassignment",
            "Breach of law or criminal participation injuries",
            "Any external congenital anomalies"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 200000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMax": 4
        }
    },
    {
        "id": "health-icici-lombard-shield",
        "provider": "ICICI Lombard General",
        "name": "ICICI Lombard Complete Health Shield",
        "type": "health",
        "premium": 1350,
        "coverageLimit": 1200000,
        "deductible": 0,
        "waitingPeriod": "24 Months for pre-existing conditions",
        "claimRatio": "97.8%",
        "coPay": "No co-payment",
        "features": [
            "Donor Expenses cover up to the full Sum Insured",
            "Worldwide emergency cover add-on option available",
            "No claim bonus protector retains bonus despite minor claims",
            "Compassionate visit allowance for family members"
        ],
        "inclusions": [
            "Day care procedures covered without any restriction",
            "Pre and post hospitalization covered up to 60/90 days respectively",
            "Domiciliary treatment covered up to sum insured"
        ],
        "exclusions": [
            "Alcohol or drug abuse rehab and detox therapies",
            "Sleep apnea and sleep-related disorders",
            "Refractive errors correction surgery (LASIK) under 7.5 dioptre"
        ],
        "suitabilityRules": {
            "ageMax": 70,
            "incomeMin": 400000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMax": 6
        }
    },
    {
        "id": "health-sbi-arogyasanjeevani",
        "provider": "SBI General Insurance",
        "name": "SBI General Arogya Sanjeevani",
        "type": "health",
        "premium": 750,
        "coverageLimit": 500000,
        "deductible": 0,
        "waitingPeriod": "48 Months for pre-existing conditions",
        "claimRatio": "93.4%",
        "coPay": "5% co-payment standard across all ages",
        "features": [
            "Highly affordable standard regulatory design policy",
            "No Claim Bonus of 5% for each claim-free year (up to 50%)",
            "Capped room rent at 2% of Sum Insured daily (max ₹5,000)",
            "AYUSH treatment fully covered at government hospitals"
        ],
        "inclusions": [
            "All day-care procedures covered up to 100%",
            "Cataract treatment covered up to ₹40,000 or 25% of sum insured",
            "ICU expenses covered up to 5% of sum insured daily"
        ],
        "exclusions": [
            "Weight management treatments or obesity therapies",
            "Plastic or cosmetic surgeries unless reconstructive due to injury",
            "Rest cure, rehabilitation, or physical therapy"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMax": 1000000,
            "riskAllowed": ["low", "medium"],
            "dependentsMax": 4
        }
    },
    {
        "id": "health-aditya-birla-activ",
        "provider": "Aditya Birla Health Insurance",
        "name": "Aditya Birla Activ Health Platinum",
        "type": "health",
        "premium": 1450,
        "coverageLimit": 1000000,
        "deductible": 0,
        "waitingPeriod": "36 Months for pre-existing conditions",
        "claimRatio": "95.9%",
        "coPay": "No co-payment",
        "features": [
            "HealthReturns: Earn up to 100% of premium back by staying active",
            "Chronic Management Program covers diabetes/hypertension from day one",
            "Mental health counseling and wellness coaching included",
            "Premium waiver in case of permanent total disability"
        ],
        "inclusions": [
            "Inpatient hospitalization fully covered up to sum insured",
            "Post-hospitalization covered up to 180 days",
            "Dental consultations and vaccinations covered"
        ],
        "exclusions": [
            "Experimental or unproven clinical treatments",
            "Self-inflicted injuries or suicide attempts",
            "Breach of law or criminal participation injuries"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 350000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMax": 5
        }
    },
    # --- LIFE INSURANCE (Additional Policies) ---
    {
        "id": "life-max-life-smart-secure",
        "provider": "Max Life Insurance",
        "name": "Max Life Smart Secure Plus",
        "type": "life",
        "premium": 790,
        "coverageLimit": 10000000,
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "99.5%",
        "coPay": "Not applicable",
        "features": [
            "Special discounted rates for non-smokers and female profiles",
            "Increasing cover option: Sum insured grows by 5% yearly to beat inflation",
            "Premium break option allows skipping premium in financial distress",
            "Critical illness rider covers 40 severe medical conditions"
        ],
        "inclusions": [
            "Tax deductions up to ₹1.5 Lakhs under Section 80C",
            "Immediate terminal illness benefit payout of 100% of sum insured",
            "Waiver of premium on accidental total permanent disability"
        ],
        "exclusions": [
            "Suicide within the first 12 months of policy issuance",
            "War, aggression, invasion, or civil commotion",
            "Accidents resulting from high-altitude adventure sports"
        ],
        "suitabilityRules": {
            "ageMax": 60,
            "incomeMin": 350000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMin": 1
        }
    },
    {
        "id": "life-sbi-life-esearch",
        "provider": "SBI Life Insurance",
        "name": "SBI Life eShield Next",
        "type": "life",
        "premium": 890,
        "coverageLimit": 10000000,
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "98.5%",
        "coPay": "Not applicable",
        "features": [
            "Better Half Benefit: Auto life cover for spouse upon death of primary",
            "No medical report checkup required for standard low-risk profiles under age 35",
            "Highly competitive rates backed by the country's largest banking conglomerate",
            "Optional accidental death benefit cover up to ₹1 Crore extra"
        ],
        "inclusions": [
            "Nominee lump sum payment options or monthly annuity installments",
            "Terminal illness benefit paid out immediately on professional diagnosis",
            "Section 10(10D) tax exemption on death benefit payout"
        ],
        "exclusions": [
            "Suicide within 12 months of policy commencement",
            "Intoxicated driving accidents or chemical substance abuse",
            "Participation in unauthorized aviation or motorsports"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 300000,
            "riskAllowed": ["low", "medium"],
            "dependentsMin": 1
        }
    },
    {
        "id": "life-tata-aia-sampoorna",
        "provider": "Tata AIA Life Insurance",
        "name": "Tata AIA Maha Raksha Supreme",
        "type": "life",
        "premium": 920,
        "coverageLimit": 12000000,
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "99.0%",
        "coPay": "Not applicable",
        "features": [
            "Pay to age 85 option with regular, limited, or single premium paying term",
            "Special premium rates for non-tobacco users and corporate employees",
            "Option to restore or increase cover at key life milestones (marriage/childbirth)",
            "Comprehensive health rider options covering cardiac and cancer events"
        ],
        "inclusions": [
            "Full death benefit paid to nominee with high-claims reliability index",
            "Terminal illness lump sum cover up to ₹2 Crores",
            "All premiums returned at maturity if return-of-premium option selected"
        ],
        "exclusions": [
            "Suicide within the first 12 months of risk cover activation",
            "Aviation sports or extreme activities unless professional",
            "Military service during active warfare"
        ],
        "suitabilityRules": {
            "ageMax": 65,
            "incomeMin": 500000,
            "riskAllowed": ["low", "medium", "high"],
            "dependentsMin": 1
        }
    },
    {
        "id": "life-bajaj-allianz-eshield",
        "provider": "Bajaj Allianz Life",
        "name": "Bajaj Allianz eTouch Smart Term",
        "type": "life",
        "premium": 830,
        "coverageLimit": 10000000,
        "deductible": 0,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "98.0%",
        "coPay": "Not applicable",
        "features": [
            "Option to pay regular premiums or limited premiums for 5/10/15 years",
            "Accidental total permanent disability waiver of premium built-in",
            "Loyalty discount program for existing banking/health policyholders",
            "Fast digital underwriting with instant medical checkup appointments"
        ],
        "inclusions": [
            "Nominee gets death benefit as lump sum + monthly regular payouts",
            "Critical illness rider covering 34 major diagnoses",
            "Section 80C tax deduction of up to ₹1.5 Lakhs"
        ],
        "exclusions": [
            "Suicide within 12 months of risk inception",
            "Death due to nuclear, chemical, or biological war events",
            "Participation in professional street racing or illegal acts"
        ],
        "suitabilityRules": {
            "ageMax": 60,
            "incomeMin": 300000,
            "riskAllowed": ["low", "medium"],
            "dependentsMin": 1
        }
    },
    # --- VEHICLE INSURANCE (Additional Policies) ---
    {
        "id": "vehicle-hdfc-ergo-motor",
        "provider": "HDFC Ergo General",
        "name": "HDFC Ergo Motor Comprehensive Plus",
        "type": "vehicle",
        "premium": 580,
        "coverageLimit": 600000,
        "deductible": 1200,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "98.4%",
        "coPay": "Not applicable",
        "features": [
            "Zero depreciation bumper-to-bumper rider covering glass, plastic, and fiber",
            "Emergency roadside assistance covers vehicle towing up to 100km free",
            "NCB Protection: Retains No Claim Bonus discount after a single claim",
            "Cashless repairs across 6,800+ network garages in India"
        ],
        "inclusions": [
            "Loss or damage due to natural calamities like flood, storm, and earthquake",
            "Burglary, theft, and malicious vandalism fully covered",
            "Third party unlimited bodily injury and ₹7.5 Lakhs property damage"
        ],
        "exclusions": [
            "Normal wear and tear and aging of mechanical or electrical components",
            "Driving without a valid license or under influence of alcohol/drugs",
            "Consequential damage to engine due to hydrostatic lock"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium", "high"]
        }
    },
    {
        "id": "vehicle-sbi-general-car",
        "provider": "SBI General Insurance",
        "name": "SBI General Private Car Comprehensive",
        "type": "vehicle",
        "premium": 480,
        "coverageLimit": 500000,
        "deductible": 1000,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "95.5%",
        "coPay": "Not applicable",
        "features": [
            "Highly trusted service with rapid direct surveyor verification",
            "Zero depreciation add-on protects metal and plastic repair expenses",
            "Consumables add-on covers oils, engine coolant, and lubricants",
            "Cashless settlement within 24 hours at partner network workshops"
        ],
        "inclusions": [
            "Own-damage protection from self-ignition, fire, or explosion",
            "Mandatory personal accident cover for owner-driver up to ₹15 Lakhs",
            "Legal liability to paid drivers or vehicle cleaning staff"
        ],
        "exclusions": [
            "Normal depreciation of tires/tubes unless damaged in an accident",
            "Vehicle used for commercial carriage or hire purposes",
            "Mechanical breakdown, wear and tear, or electrical failures"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium"]
        }
    },
    {
        "id": "vehicle-digit-car-comp",
        "provider": "Go Digit General",
        "name": "Go Digit Car Comprehensive",
        "type": "vehicle",
        "premium": 520,
        "coverageLimit": 550000,
        "deductible": 1000,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "96.8%",
        "coPay": "Not applicable",
        "features": [
            "100% Smartphone self-survey for lightning fast claims within 2 hours",
            "Zero depreciation cover allows full bumper-to-bumper cost recovery",
            "Return to Invoice: Get full original ex-showroom price on total theft",
            "Pick-up and drop service with 6-month warranty on network repairs"
        ],
        "inclusions": [
            "Loss or damage in transit by road, rail, air, or waterway",
            "Natural and man-made disasters (riot, strike, terrorism) covered",
            "Third party property damage covered up to ₹7.5 Lakhs"
        ],
        "exclusions": [
            "Vehicle driving by unlicensed drivers or underage profiles",
            "Driving under the influence of alcohol, drugs, or illegal substances",
            "Damage occurring outside standard geographic limits of India"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium", "high"]
        }
    },
    {
        "id": "vehicle-reliance-general-car",
        "provider": "Reliance General Insurance",
        "name": "Reliance General Car Comprehensive",
        "type": "vehicle",
        "premium": 460,
        "coverageLimit": 450000,
        "deductible": 1000,
        "waitingPeriod": "None (Immediate activation)",
        "claimRatio": "94.8%",
        "coPay": "Not applicable",
        "features": [
            "Zero depreciation cover handles cost of rubber/plastic replacements",
            "Roadside assistance add-on handles flat tire, towing, and minor key repairs",
            "NCB Retention cover protects discount eligibility across policy terms",
            "Cashless repairs across 3,500+ network garages in India"
        ],
        "inclusions": [
            "Own-damage protection from fire, theft, natural disasters, or accidents",
            "Third-party liability standard legally mandated covers",
            "Personal accident insurance for owner-driver included"
        ],
        "exclusions": [
            "Consequential engine damages due to water ingestion or engine cranking",
            "Depreciation on plastic and rubber components unless riders are active",
            "Mechanical/electrical failure without accident"
        ],
        "suitabilityRules": {
            "ageMin": 18,
            "riskAllowed": ["low", "medium"]
        }
    }
]

STATIC_FAQS = [
    {
        "keywords": ["waiting period", "wait period", "pre-existing", "disease"],
        "question": "What is a waiting period in health insurance policies in India?",
        "answer": "Under IRDAI regulations, a waiting period is the duration during which specific medical treatments or pre-existing diseases (like diabetes or hypertension) are not covered by the insurer. Standard health policies in India have pre-existing waiting periods ranging from 24 to 36 months. However, standard accidental hospitalizations have zero waiting period and are covered immediately from day one."
    },
    {
        "keywords": ["claim", "file claim", "claim process", "procedures", "settlement"],
        "question": "How do I file a claim and what is the typical procedure in India?",
        "answer": "For Cashless treatment, you must seek treatment at a network hospital. Present your health e-card at the TPA desk, and they will coordinate directly with the insurer for pre-authorization. For Reimbursement, pay the hospital bills directly, collect all original discharge summaries, prescriptions, diagnostic reports, and invoices, then submit them to the insurer along with a completed claim form within 30 days of discharge."
    },
    {
        "keywords": ["deductible", "deductibles", "out of pocket"],
        "question": "What is a deductible and how does it affect my premium?",
        "answer": "A deductible is the initial fixed amount you must pay out-of-pocket for medical services or vehicle repairs before your insurance provider starts paying. In India, compulsorily deductibles are standard in motor policies (ranging from ₹1,000 to ₹1,500). Choosing a voluntary higher deductible lowers your premium because you absorb more risk, while a lower deductible increases your monthly or annual premium."
    },
    {
        "keywords": ["co-pay", "copayment", "co pay"],
        "question": "What is a co-payment (co-pay)?",
        "answer": "A co-payment is a predefined percentage of the total claim amount that you agree to pay, while the insurer covers the remaining balance. For example, with a 10% co-payment on a ₹10,000 hospital bill, you pay ₹1,000 and the insurer pays ₹9,000. In India, co-payments are common in senior citizen plans or plans issued for higher-risk cities to help keep premium rates affordable."
    },
    {
        "keywords": ["tax", "tax benefit", "section 80c", "section 80d"],
        "question": "What are the tax benefits of buying insurance in India?",
        "answer": "Insurance in India offers significant tax exemptions under the Income Tax Act. Health insurance premiums qualify for a tax deduction of up to ₹25,000 (and up to ₹50,000 for senior citizens) under Section 80D. Life insurance premiums qualify for tax deductions up to ₹1.5 Lakhs under Section 80C, and death benefits are entirely tax-free under Section 10(10D)."
    },
    {
        "keywords": ["claim ratio", "claim settlement", "csr", "settlement ratio"],
        "question": "What does the claim settlement ratio (CSR) mean?",
        "answer": "The Claim Settlement Ratio (CSR) is the percentage of total claims approved and paid out by an insurance provider compared to the total claims received in a financial year. It is published annually by the IRDAI. A higher CSR (e.g. 97% or above) indicates a highly reliable and claim history, which makes the provider highly recommended for term life and health policies."
    },
    {
        "keywords": ["third party", "comprehensive", "vehicle cover", "own damage"],
        "question": "What is third-party liability vs. comprehensive vehicle insurance in India?",
        "answer": "Under the Motor Vehicles Act in India, Third-Party Liability insurance is legally mandatory and covers damages, bodily injuries, or death caused by your vehicle to third parties, but does not cover damage to your own vehicle. Comprehensive Vehicle insurance covers both third-party liabilities and own-damage caused by accidents, theft, fire, vandalism, or natural disasters, and allows zero-depreciation riders."
    },
    {
        "keywords": ["hi", "hello", "hey", "greetings", "good morning", "good afternoon", "good evening"],
        "question": "Hello! Can you help me?",
        "answer": "Greetings! I am your dedicated AI insurance advisory assistant. Although my real-time server connection is operating in local mode, I am fully equipped to explain policy clauses, Indian IRDAI guidelines, tax benefits under Section 80D, or compare matched plans. You can select one of the comprehensive preset topics on the left sidebar, or ask me specific questions about coverage, claims, or tax benefits."
    },
    {
        "keywords": ["who are you", "what is this", "what do you do", "about you"],
        "question": "Who are you and what does this portal do?",
        "answer": "I am an advanced underwriting and insurance recommendation advisor designed to evaluate HDFC Ergo, Star Health, LIC, and other leading Indian policy structures. I utilize Claim Settlement Ratio (CSR) parameters and health profiles to recommend optimal coverage in Rupees (₹) under IRDAI guidelines. Since our live OpenRouter channel is currently offline, I am serving you from my local secure client knowledge base."
    },
    {
        "keywords": ["thanks", "thank you", "great", "awesome", "ok", "okay"],
        "question": "Thank you for the information!",
        "answer": "You are very welcome! Providing clear, professional insurance insights is my priority. Please let me know if you would like me to explain anything about Section 80D deductions, claims procedures, compulsory deductibles, or specific policy exclusions."
    },
    {
        "keywords": ["help", "guide", "what to do", "instructions"],
        "question": "How do I get started with this portal?",
        "answer": "Certainly! To begin, complete the User Profiling form across Demographics, Financials, and Health/Vehicle steps. Once analyzed, I will dynamically recommend eligible Indian plans, allow side-by-side comparison matrices, generate a downloadable PDF report, and assist you in answering underwriting queries."
    }
]


# --- SQLITE DATABASE CREATION, TABLE SCHEMA, AND SEEDING ---
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create policies table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS policies (
            id TEXT PRIMARY KEY,
            provider TEXT,
            name TEXT,
            type TEXT,
            premium INTEGER,
            coverageLimit INTEGER,
            deductible INTEGER,
            waitingPeriod TEXT,
            claimRatio TEXT,
            coPay TEXT,
            features TEXT,
            inclusions TEXT,
            exclusions TEXT,
            suitabilityRules TEXT
        )
    ''')
    
    # Create faqs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS faqs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keywords TEXT,
            question TEXT,
            answer TEXT
        )
    ''')
    
    # Create applications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id TEXT,
            fullname TEXT,
            email TEXT,
            mobile TEXT,
            pan TEXT,
            reference_code TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # Seed policies if table is empty
    cursor.execute('SELECT COUNT(*) FROM policies')
    if cursor.fetchone()[0] == 0:
        for p in STATIC_POLICIES:
            cursor.execute('''
                INSERT INTO policies (id, provider, name, type, premium, coverageLimit, deductible, waitingPeriod, claimRatio, coPay, features, inclusions, exclusions, suitabilityRules)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                p['id'], p['provider'], p['name'], p['type'], p['premium'], p['coverageLimit'],
                p['deductible'], p['waitingPeriod'], p['claimRatio'], p['coPay'],
                json.dumps(p['features']), json.dumps(p['inclusions']), json.dumps(p['exclusions']),
                json.dumps(p['suitabilityRules'])
            ))
            
    # Seed faqs if table is empty
    cursor.execute('SELECT COUNT(*) FROM faqs')
    if cursor.fetchone()[0] == 0:
        for f in STATIC_FAQS:
            cursor.execute('''
                INSERT INTO faqs (keywords, question, answer)
                VALUES (?, ?, ?)
            ''', (
                json.dumps(f['keywords']), f['question'], f['answer']
            ))
            
    conn.commit()
    conn.close()


# --- DYNAMIC PERSISTENCE LAYER LOADER ---
def load_insurance_db():
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Load policies from SQLite
    cursor.execute('SELECT * FROM policies')
    policies = []
    for row in cursor.fetchall():
        policies.append({
            "id": row["id"],
            "provider": row["provider"],
            "name": row["name"],
            "type": row["type"],
            "premium": row["premium"],
            "coverageLimit": row["coverageLimit"],
            "deductible": row["deductible"],
            "waitingPeriod": row["waitingPeriod"],
            "claimRatio": row["claimRatio"],
            "coPay": row["coPay"],
            "features": json.loads(row["features"]),
            "inclusions": json.loads(row["inclusions"]),
            "exclusions": json.loads(row["exclusions"]),
            "suitabilityRules": json.loads(row["suitabilityRules"])
        })
        
    # Load faqs from SQLite
    cursor.execute('SELECT * FROM faqs')
    faqs = []
    for row in cursor.fetchall():
        faqs.append({
            "keywords": json.loads(row["keywords"]),
            "question": row["question"],
            "answer": row["answer"]
        })
        
    conn.close()
    return {
        "policies": policies,
        "faqs": faqs
    }

# Execute dynamic load to pop the global INSURANCE_DB dict for app compatibility
INSURANCE_DB = load_insurance_db()


# --- DATABASE INSERT HELPER FOR NEW DIRECT APPLICATIONS ---
def save_application(plan_id, fullname, email, mobile, pan, ref_code):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO applications (plan_id, fullname, email, mobile, pan, reference_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (plan_id, fullname, email, mobile, pan.upper(), ref_code))
        conn.commit()
        conn.close()
        print(f"Database: Saved application record ({ref_code}) for plan '{plan_id}' in SQLite successfully.")
        return True
    except Exception as e:
        print("Database error occurred while saving policy application:", e)
        return False
