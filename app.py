from flask import Flask, render_template, request, redirect, session, send_from_directory
import os
import webbrowser
from threading import Timer
from db import INSURANCE_DB

app = Flask(__name__, static_url_path='', static_folder='.')
app.secret_key = 'advisory_secret_signing_key_2026_flask'

# Parse OpenRouter API key asynchronously at startup from .env
open_router_api_key = ''
if os.path.exists('.env'):
    with open('.env', 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('OPENROUTER_API_KEY='):
                key_part = line.split('OPENROUTER_API_KEY=')[1].split('#')[0].strip()
                open_router_api_key = key_part.strip("'\"")
                print("Backend: OpenRouter API key parsed successfully.")

# Custom template filter for comma formatting in Rupees (₹)
@app.template_filter('comma_format')
def comma_format(value):
    if value is None:
        return "0"
    try:
        return f"{int(value):,}"
    except ValueError:
        return str(value)

# --- UNDERWRITING MATH ALGORITHMS (PORTED FROM JS) ---

def calculate_premium_for_user(policy, profile):
    multiplier = 1.0
    base_premium = policy['premium']
    
    # 1. Escalations by Age Risk Brackets
    age = int(profile['age'])
    if age > 50:
        multiplier += 0.50  # +50% age loading
    elif age > 30:
        multiplier += 0.20  # +20% age loading
        
    # 2. Health & Life Insurance Escalation Rules
    if policy['type'] in ['health', 'life']:
        diagnoses = profile.get('diagnoses', {})
        if diagnoses.get('cardio'): multiplier += 0.40  # +40% cardiovascular loading
        if diagnoses.get('diab'): multiplier += 0.25    # +25% diabetes loading
        if diagnoses.get('resp'): multiplier += 0.15    # +15% respiratory loading
        if diagnoses.get('hyper'): multiplier += 0.20   # +20% hypertension loading
        
        if profile.get('hasMedicalReport'):
            multiplier += 0.10  # +10% medical review buffer
            
    # 3. Specific Term Life Insurance Rules
    if policy['type'] == 'life':
        if profile.get('smoker') == 'yes':
            multiplier += 0.30  # +30% smoker loading
            
    # 4. Specific Motor Vehicle Insurance Rules
    if policy['type'] == 'vehicle' and profile.get('vehicleDetails'):
        veh = profile['vehicleDetails']
        base_premium = round(int(veh['idv']) * 0.0012)
        current_year = 2026
        veh_age = max(0, current_year - int(veh['year']))
        multiplier += (veh_age * 0.04)  # +4% loading per year of vehicle age
        
    # 5. Lifestyle risk factor modifier
    if profile.get('lifestyle') == 'high':
        multiplier += 0.20
    elif profile.get('lifestyle') == 'medium':
        multiplier += 0.08
        
    return round(base_premium * multiplier)

def calculate_recommendations(profile):
    matched_plans = []
    interests = profile.get('interests', {})
    
    # Session healing safeguard: if interests checklist has no selected items (e.g. from a stale/corrupted session state),
    # recover automatically by defaulting to health & life coverage.
    if not interests or not any(interests.values()):
        interests = {'health': True, 'life': True, 'vehicle': False}
        profile['interests'] = interests
        
    for policy in INSURANCE_DB['policies']:
        # Route matches based on interests checklist
        if policy['type'] == 'health' and not interests.get('health'): continue
        if policy['type'] == 'life' and not interests.get('life'): continue
        if policy['type'] == 'vehicle' and not interests.get('vehicle'): continue
        
        score = 100
        suitability_reason = 'Favorable match'
        
        # Demographics Rules
        rules = policy.get('suitabilityRules', {})
        age = int(profile['age'])
        dependents = int(profile['dependents'])
        income = int(profile['income'])
        lifestyle = profile['lifestyle']
        budget = int(profile['budget'])
        goal = profile['goal']
        
        # Age bounds
        if rules.get('ageMin') and age < rules['ageMin']: continue
        if rules.get('ageMax') and age > rules['ageMax']: continue
        
        # Dependents limits
        if rules.get('dependentsMin') and dependents < rules['dependentsMin']:
            score -= 20
            suitability_reason = 'Sub-optimal for dependents count'
        if rules.get('dependentsMax') and dependents > rules['dependentsMax']:
            score -= 15
            suitability_reason = 'Premium coverage capping limits'
            
        # Income thresholds
        if rules.get('incomeMin') and income < rules['incomeMin']:
            score -= 30
            suitability_reason = 'Premium cost surpasses income threshold'
        if rules.get('incomeMax') and income > rules['incomeMax']:
            score -= 10
            
        # Risk factors
        if rules.get('riskAllowed') and lifestyle not in rules['riskAllowed']:
            score -= 25
            suitability_reason = 'High occupational/lifestyle risk surcharge applies'
            
        # Premium pricing calculations
        underwritten_premium = calculate_premium_for_user(policy, profile)
        budget_diff = budget - underwritten_premium
        
        if budget_diff < 0:
            over_budget_penalty = min(40, round(abs(budget_diff) * 0.05))
            score -= over_budget_penalty
            suitability_reason = 'Premium surpasses target budget'
        else:
            score += 8
            
        # Goal alignments
        if goal == 'health-shield' and policy['type'] == 'health':
            score += 15
            suitability_reason = 'Excellent alignment with Health Shielding goal'
        elif goal == 'wealth-transfer' and policy['type'] == 'life':
            score += 15
            suitability_reason = 'Excellent alignment with Legacy Wealth goals'
        elif goal == 'asset-safety' and policy['type'] == 'vehicle':
            score += 15
            suitability_reason = 'Aligned with vehicle protection requirements'
            
        final_score = max(35, min(100, score))
        
        matched_plans.append({
            **policy,
            'calculatedPremium': underwritten_premium,
            'matchScore': final_score,
            'suitabilityReason': suitability_reason
        })
        
    matched_plans.sort(key=lambda x: x['matchScore'], reverse=True)
    return matched_plans

def run_estimator_calc(estimator):
    match_count = 0
    min_prem = 99999
    max_prem = 0
    
    simulated_age = 25 if estimator['ageGroup'] == 'young' else (40 if estimator['ageGroup'] == 'middle' else 60)
    simulated_smoker = estimator['smoker']
    simulated_health = estimator['health']
    simulated_cover = int(estimator['cover'])
    
    for policy in INSURANCE_DB['policies']:
        # Bounding rules
        rules = policy.get('suitabilityRules', {})
        if rules.get('ageMax') and simulated_age > rules['ageMax']: continue
        if rules.get('ageMin') and simulated_age < rules['ageMin']: continue
        if simulated_health == 'mild' and rules.get('riskAllowed') and 'medium' not in rules['riskAllowed']: continue
        
        # Premiums calculation
        multiplier = 1.0
        base_premium = policy['premium']
        
        if simulated_age > 50: multiplier += 0.50
        elif simulated_age > 30: multiplier += 0.20
        
        if policy['type'] in ['health', 'life']:
            if simulated_health == 'mild': multiplier += 0.25
            
        if policy['type'] == 'life' and simulated_smoker == 'yes':
            multiplier += 0.30
            
        if policy['type'] == 'vehicle':
            base_premium = round(500000 * 0.0012)
            multiplier += (2 * 0.04)
            
        calculated_prem = round(base_premium * multiplier)
        
        # Scale with cover limits
        final_premium = calculated_prem
        if policy['type'] in ['health', 'life']:
            base_limit = policy['coverageLimit']
            scale_factor = (simulated_cover / base_limit) ** 0.5
            final_premium = round(calculated_prem * scale_factor)
            
        match_count += 1
        if final_premium < min_prem: min_prem = final_premium
        if final_premium > max_prem: max_prem = final_premium
        
    if match_count > 0:
        return match_count, min_prem, max_prem
    return 0, 0, 0

def get_diagnostics_loading(profile):
    loading_pct = 0
    age = int(profile['age'])
    if age > 50: loading_pct += 50
    elif age > 30: loading_pct += 20
    
    diagnoses = profile.get('diagnoses', {})
    if diagnoses.get('cardio'): loading_pct += 40
    if diagnoses.get('diab'): loading_pct += 25
    if diagnoses.get('resp'): loading_pct += 15
    if diagnoses.get('hyper'): loading_pct += 20
    
    if profile.get('smoker') == 'yes': loading_pct += 30
    if profile.get('lifestyle') == 'high': loading_pct += 20
    return loading_pct

def run_local_faq_search(query_text):
    text_lower = query_text.lower()
    match_found = None
    
    for faq in INSURANCE_DB['faqs']:
        # Match keywords against text
        for kw in faq['keywords']:
            kw_low = kw.lower()
            clean_kw = kw_low.replace(' ', '').replace('-', '')
            clean_text = text_lower.replace(' ', '').replace('-', '')
            if clean_kw in clean_text:
                match_found = faq
                break
            
            words = kw_low.split()
            if len(words) > 1 and all(w in text_lower for w in words):
                match_found = faq
                break
        if match_found:
            break
            
    if match_found:
        return match_found['answer']
    else:
        return f"""I have received your custom query regarding "{query_text}". While our live AI server connection is currently offline, I can help you with local calculations. Please try typing key topics such as:
<br><br>
• <strong>"tax"</strong> or <strong>"Section 80D"</strong> - to learn about deductions in India<br>
• <strong>"waiting period"</strong> - to read about pre-existing conditions<br>
• <strong>"claim"</strong> or <strong>"procedures"</strong> - to understand cashless and reimbursement claims<br>
• <strong>"co-pay"</strong> - to see how elder co-payments work<br>
• <strong>"claim settlement ratio"</strong> or <strong>"CSR"</strong> - to evaluate provider trust<br>
• <strong>"third party"</strong> or <strong>"comprehensive"</strong> - to view motor liability covers
<br><br>
Alternatively, feel free to select one of our curated preset questions on the left sidebar for immediate detailed advisory."""


# --- CLIENT PAGE COMPILATION CONTEXTS ---

def render_dashboard_page(**kwargs):
    # Enforce standard session default parameters
    session.setdefault('active_tab', 'tab-dashboard')
    session.setdefault('user_name', 'Advisory User')
    session.setdefault('user_profile', None)
    session.setdefault('shortlist', [])
    session.setdefault('chat_history', [])
    session.setdefault('estimator', {
        'ageGroup': 'young',
        'smoker': 'no',
        'health': 'none',
        'cover': 1000000
    })
    session.setdefault('form_step', 1)
    
    # Standardize draft profile state
    session.setdefault('draft_profile', {
        'name': 'Advisory User',
        'age': 25,
        'gender': 'male',
        'dependents': 1,
        'interests': {'health': True, 'life': True, 'vehicle': False},
        'income': 750000,
        'budget': 5000,
        'goal': 'health-shield',
        'smoker': 'no',
        'policyTerm': '30',
        'occupation': 'salaried',
        'healthStatus': 'excellent',
        'lifestyle': 'low',
        'diagnoses': {'cardio': False, 'diab': False, 'resp': False, 'hyper': False},
        'vehicleDetails': {'type': 'car', 'year': 2024, 'rto': 'MH-12', 'idv': 500000}
    })
    
    # Session healing check for existing stale sessions
    if session.get('draft_profile'):
        draft = session['draft_profile']
        if not draft.get('interests') or not any(draft.get('interests', {}).values()):
            draft['interests'] = {'health': True, 'life': True, 'vehicle': False}
            session['draft_profile'] = draft
            
    if session.get('user_profile'):
        profile = session['user_profile']
        if not profile.get('interests') or not any(profile.get('interests', {}).values()):
            profile['interests'] = {'health': True, 'life': True, 'vehicle': False}
            session['user_profile'] = profile

    active_tab = session['active_tab']
    user_profile = session['user_profile']
    shortlist = session['shortlist']
    chat_history = session['chat_history']
    estimator = session['estimator']
    form_step = session['form_step']
    draft_profile = session['draft_profile']
    
    tab_titles = {
        'tab-dashboard': ('Dashboard Overview', 'Monitor recommendation state, configure profiles, and run plan queries.'),
        'tab-profile': ('User Profiling', 'Complete the structured questionnaire to calculate matched premiums.'),
        'tab-recommendations': ('Policy Recommendations', 'Dynamic plan matching generated based on demographics and budget.'),
        'tab-compare': ('Side-by-Side Comparison', 'Compare premium structures, cover limits, and exclusion scopes.'),
        'tab-faq': ('FAQ Knowledge Center', 'Automated advisor explains insurance clauses and claims in plain language.'),
        'tab-report': ('Executive Policy Report', 'Review and print the formal executive summary formatted for PDF output.')
    }
    title, subtitle = tab_titles.get(active_tab, ('Dashboard Overview', ''))
    
    # Match plans calculation
    recommended_plans = []
    if user_profile:
        recommended_plans = calculate_recommendations(user_profile)
        
    # Categories filter logic
    active_filter = request.args.get('filter', 'all')
    filtered_recs = recommended_plans
    if active_filter != 'all':
        filtered_recs = [p for p in recommended_plans if p['type'] == active_filter]
        
    # Estimators calculations
    est_count, est_min, est_max = run_estimator_calc(estimator)
    
    # Segment details diagnostics
    focus_label = 'Balanced Coverage'
    profile_for_goal = user_profile or draft_profile
    if profile_for_goal:
        goal_val = profile_for_goal.get('goal')
        if goal_val == 'health-shield': focus_label = 'Medical Shielding'
        elif goal_val == 'wealth-transfer': focus_label = 'Wealth Legacy'
        elif goal_val == 'asset-safety': focus_label = 'Asset Safety'
        
    loading_pct = 0
    avg_score = 90
    if user_profile:
        loading_pct = get_diagnostics_loading(user_profile)
        if recommended_plans:
            avg_score = round(sum(p['matchScore'] for p in recommended_plans) / len(recommended_plans))
            
    shortlist_ids = [p['id'] for p in shortlist]
    
    # opened topic details drawer
    opened_topic = request.args.get('opened_topic')
    opened_topic_title = ''
    opened_topic_content = ''
    
    insights_data = {
      'tax': ("Section 80D Tax Relief", "<strong>Section 80D (Health Insurance)</strong>:<br>Allows tax deductions on premiums paid for health policies. You can claim up to <strong>₹25,000</strong> annually for self, spouse, and kids. If you pay premiums for senior citizen parents (age 60+), you qualify for an additional deduction of up to <strong>₹50,000</strong>, bringing the total potential relief to <strong>₹75,000</strong>.<br><br><strong>Section 80C (Life Insurance)</strong>:<br>Allows deductions up to <strong>₹1,50,000</strong> on term life insurance premiums paid in a financial year. Additionally, death benefits received by nominees are entirely tax-free under <strong>Section 10(10D)</strong>."),
      'waiting': ("Waiting Periods Scope", "Under IRDAI guidelines, a <strong>waiting period</strong> is the time that must elapse before coverage begins for specific conditions.<br><br>• <strong>Pre-Existing Conditions</strong>: Diseases like diabetes or BP diagnosed before policy inception typically carry a <strong>24 to 36-month</strong> waiting period.<br>• <strong>Standard Initial Wait</strong>: Standard policies have a <strong>30-day initial waiting period</strong> for any illnesses (excludes accidental injuries).<br>• <strong>Accidental Events</strong>: Accidental emergency hospitalizations carry <strong>zero waiting period</strong> and are covered fully from hour one of policy inception."),
      'csr': ("Claim Ratios (CSR)", "The <strong>Claim Settlement Ratio (CSR)</strong> is published annually by the IRDAI. It measures the percentage of claims an insurer successfully approved and paid out compared to the total claims received.<br><br>• <strong>Significance</strong>: A high CSR (such as <strong>97.5% to 99.5%</strong>) indicates a highly reliable and client-friendly company with very low rejection rates.<br>• <strong>Advisory recommendation</strong>: Insurers like Max Life, HDFC Ergo, LIC, and Star Health maintain premium tier CSR metrics. We strongly recommend prioritizing providers with a CSR of <strong>97% or above</strong> when selecting term life or comprehensive health covers."),
      'motor': ("Motor Cover Mechanics", "In India, motor insurance comprises two distinct segments:<br><br>• <strong>Third-Party Liability Cover</strong>: Mandated by the Motor Vehicles Act, 1988. It covers unlimited legal liability for third-party bodily injury/death and up to ₹7.5 Lakhs for property damage. It does <em>not</em> cover damages to your own vehicle.<br>• <strong>Comprehensive Cover</strong>: Covers third-party liability <em>and</em> Own Damage (OD) resulting from accidents, fire, theft, vandalism, and natural calamities (floods, earthquakes). It allows key add-ons like <strong>Zero-Depreciation</strong> (pays bumper-to-bumper repairs without mechanical age depreciation caps).")
    }
    
    if opened_topic in insights_data:
        opened_topic_title, opened_topic_content = insights_data[opened_topic]
        
    # details modal & apply modal query variables
    view_plan_id = request.args.get('view_plan')
    opened_modal_plan = None
    if view_plan_id:
        if recommended_plans:
            opened_modal_plan = next((p for p in recommended_plans if p['id'] == view_plan_id), None)
        if not opened_modal_plan:
            # Fallback direct search in policies
            db_plan = next((p for p in INSURANCE_DB['policies'] if p['id'] == view_plan_id), None)
            if db_plan:
                sim_profile = user_profile or draft_profile
                opened_modal_plan = {
                    **db_plan,
                    'calculatedPremium': calculate_premium_for_user(db_plan, sim_profile),
                    'matchScore': 90
                }
                
    apply_plan_id = request.args.get('apply_plan')
    opened_apply_plan = None
    if apply_plan_id:
        opened_apply_plan = next((p for p in INSURANCE_DB['policies'] if p['id'] == apply_plan_id), None)
        
    # Comparison table specs
    cheapest_plan_id = ''
    highest_csr_plan_id = ''
    advisor_conclusion = ''
    if shortlist:
        sorted_cheapest = sorted(shortlist, key=lambda x: x['calculatedPremium'])
        cheapest_plan_id = sorted_cheapest[0]['id']
        sorted_csr = sorted(shortlist, key=lambda x: float(x['claimRatio'].replace('%', '')), reverse=True)
        highest_csr_plan_id = sorted_csr[0]['id']
        
        # advisor matrix analysis
        cheapest = sorted_cheapest[0]
        highestCSR = sorted_csr[0]
        maxCoverage = sorted(shortlist, key=lambda x: x['coverageLimit'], reverse=True)[0]
        
        if len(shortlist) == 1:
            plan = shortlist[0]
            advisor_conclusion = f"You have currently shortlisted <strong>{plan['name']}</strong> from {plan['provider']}. This policy offers an underwritten premium of <strong>₹{plan['calculatedPremium']:,}/mo</strong> with a coverage sum insured of <strong>₹{plan['coverageLimit']:,}</strong>. Its published Claim Settlement Ratio (CSR) stands at <strong>{plan['claimRatio']}</strong>. To obtain a mathematically optimized side-by-side recommendation and a deeper comparison report, please select at least two plans from the matched suggestions grid."
        else:
            advisor_conclusion = f"Based on your custom profile (Age: {user_profile['age'] if user_profile else 30}, Annual Income: ₹{user_profile['income'] if user_profile else 750000:,}), we have executed a comparative underwriting analysis of your shortlisted policies: <br><br>"
            if cheapest['id'] == highestCSR['id']:
                advisor_conclusion += f"Our primary recommendation is <strong>{cheapest['name']}</strong>. It represents the mathematically superior selection across all metrics, offering the most competitive premium of <strong>₹{cheapest['calculatedPremium']:,}/mo</strong> while simultaneously boasting the highest Claim Settlement Ratio (CSR) of <strong>{cheapest['claimRatio']}</strong> from {cheapest['provider']}. This yields optimal security for each Rupee spent. "
            else:
                advisor_conclusion += f"We have identified two leading strategies: <strong>{cheapest['name']}</strong> represents the most economical selection at a calculated rate of <strong>₹{cheapest['calculatedPremium']:,}/mo</strong>. Conversely, if you prioritize claim settlement reliability above all, <strong>{highestCSR['name']}</strong> is the superior choice, backed by a stellar published Claim Settlement Ratio (CSR) of <strong>{highestCSR['claimRatio']}</strong>. "
                
            if maxCoverage['coverageLimit'] > cheapest['coverageLimit']:
                advisor_conclusion += f"For high-liability shielding, <strong>{maxCoverage['name']}</strong> provides the maximum safety margin with an expansive coverage cap of <strong>₹{maxCoverage['coverageLimit']:,}</strong>. "
                
            if user_profile and any(user_profile.get('diagnoses', {}).values()):
                advisor_conclusion += f"<br><br><strong>Underwriting Warning:</strong> Due to your declared prior chronic parameters, the premium calculations reflect custom health loadings. Please verify waiting period provisions (such as <em>{cheapest['waitingPeriod']}</em>) before binding cover. Plans featuring zero co-payment and shorter waiting cycles are highly recommended for your specific medical segment."
            else:
                advisor_conclusion += f"<br><br><strong>Standard Underwriting Note:</strong> Since you have declared no major chronic history, you qualify for standard low-waiting-period terms across all selected covers."
                
    presets = INSURANCE_DB['faqs']
    live_date = "May 20, 2026"
    
    template_vars = {
        'active_tab': active_tab,
        'tab_title': title,
        'tab_subtitle': subtitle,
        'user_name': session['user_name'],
        'user_profile': user_profile,
        'shortlist': shortlist,
        'shortlist_ids': shortlist_ids,
        'shortlist_count': len(shortlist),
        'chat_history': chat_history,
        'estimator': estimator,
        'estimator_matches': est_count,
        'estimator_min_premium': f"{est_min:,}",
        'estimator_max_premium': f"{est_max:,}",
        'form_step': form_step,
        'draft_profile': draft_profile,
        'recommended_plans': filtered_recs,
        'recommended_plans_count': len(recommended_plans),
        'visible_recs_count': len(filtered_recs),
        'total_recs_count': len(recommended_plans),
        'active_filter': active_filter,
        'focus_label': focus_label,
        'loading_pct': loading_pct,
        'avg_score': avg_score,
        'presets': presets,
        'live_date': live_date,
        'opened_topic': opened_topic,
        'opened_topic_title': opened_topic_title,
        'opened_topic_content': opened_topic_content,
        'opened_modal_plan': opened_modal_plan,
        'opened_apply_plan': opened_apply_plan,
        'cheapest_plan_id': cheapest_plan_id,
        'highest_csr_plan_id': highest_csr_plan_id,
        'advisor_conclusion': advisor_conclusion,
        'report_plans': recommended_plans[:3],
        'report_ref': 90432
    }
    
    template_vars.update(kwargs)
    return render_template('index.html', **template_vars)


# --- HTTP GATE ROUTINGS ---

@app.route('/')
def home():
    tab = request.args.get('tab')
    if tab:
        session['active_tab'] = tab
    return render_dashboard_page()

@app.route('/estimator/update', methods=['POST'])
def estimator_update():
    session.setdefault('estimator', {})
    estimator = session['estimator']
    estimator['ageGroup'] = request.form.get('age_group', 'young')
    estimator['smoker'] = request.form.get('smoker', 'no')
    estimator['health'] = request.form.get('health', 'none')
    estimator['cover'] = int(request.form.get('cover', 1000000))
    session['estimator'] = estimator
    
    session['active_tab'] = 'tab-dashboard'
    return render_dashboard_page()

@app.route('/estimator/bind', methods=['POST'])
def estimator_bind():
    estimator = session.setdefault('estimator', {
        'ageGroup': 'young',
        'smoker': 'no',
        'health': 'none',
        'cover': 1000000
    })
    
    # Map estimator to draft profile
    draft = session.setdefault('draft_profile', {})
    draft['age'] = 25 if estimator['ageGroup'] == 'young' else (40 if estimator['ageGroup'] == 'middle' else 60)
    draft['smoker'] = estimator['smoker']
    draft['healthStatus'] = 'excellent' if estimator['health'] == 'none' else 'good'
    draft.setdefault('interests', {})
    draft['interests']['health'] = True
    draft['interests']['life'] = True
    draft['interests']['vehicle'] = False
    
    draft['diagnoses'] = {
        'cardio': False,
        'diab': False,
        'resp': False,
        'hyper': (estimator['health'] == 'mild')
    }
    
    session['draft_profile'] = draft
    session['form_step'] = 1
    session['active_tab'] = 'tab-profile'
    return redirect('/profile?step=1')

@app.route('/estimator/mini_faq', methods=['POST'])
def estimator_mini_faq():
    query = request.form.get('query', '').strip()
    session['active_tab'] = 'tab-dashboard'
    
    if not query:
        return render_dashboard_page()
        
    result = run_local_faq_search(query)
    return render_dashboard_page(
        mini_faq_query=query,
        mini_faq_result=result
    )

@app.route('/profile')
def profile_view():
    session['active_tab'] = 'tab-profile'
    step = request.args.get('step')
    if step:
        session['form_step'] = int(step)
    return render_dashboard_page()

@app.route('/profile/step', methods=['POST'])
def profile_step():
    action = request.form.get('action')
    draft = session.setdefault('draft_profile', {})
    
    # Step 1 input parsing
    if 'name' in request.form:
        draft['name'] = request.form.get('name')
        if request.form.get('age'): draft['age'] = int(request.form.get('age'))
        draft['gender'] = request.form.get('gender')
        if request.form.get('dependents'): draft['dependents'] = int(request.form.get('dependents'))
        
        draft['interests'] = {
            'health': 'interest_health' in request.form,
            'life': 'interest_life' in request.form,
            'vehicle': 'interest_vehicle' in request.form
        }
    
    # Step 2 input parsing
    if 'income' in request.form:
        draft['income'] = int(request.form.get('income'))
        draft['goal'] = request.form.get('goal')
        draft['budget'] = int(request.form.get('budget'))
        draft['smoker'] = request.form.get('smoker')
        draft['occupation'] = request.form.get('occupation')
        draft['policyTerm'] = request.form.get('policy_term')
    
    # Step 3 input parsing
    if 'health_status' in request.form:
        draft['healthStatus'] = request.form.get('health_status')
        draft['lifestyle'] = request.form.get('lifestyle')
        
        draft['diagnoses'] = {
            'cardio': 'diagnoses_cardio' in request.form,
            'diab': 'diagnoses_diab' in request.form,
            'resp': 'diagnoses_resp' in request.form,
            'hyper': 'diagnoses_hyper' in request.form
        }
        
        draft['vehicleDetails'] = {
            'type': request.form.get('vehicle_type', 'car'),
            'year': int(request.form.get('vehicle_year', 2024)) if request.form.get('vehicle_year') else 2024,
            'rto': request.form.get('vehicle_rto', 'MH-12'),
            'idv': int(request.form.get('vehicle_idv', 500000)) if request.form.get('vehicle_idv') else 500000
        }
        
        # Handle files
        medical_file = request.files.get('medical_file')
        if medical_file and medical_file.filename:
            filename = medical_file.filename
            draft['hasMedicalReport'] = True
            session['medical_report_name'] = filename
            
            # Check diagnoses loaded based on filename
            name_low = filename.lower()
            if 'heart' in name_low or 'cardio' in name_low: draft['diagnoses']['cardio'] = True
            if 'diab' in name_low or 'sugar' in name_low: draft['diagnoses']['diab'] = True
            if 'asthma' in name_low or 'resp' in name_low: draft['diagnoses']['resp'] = True
            if 'bp' in name_low or 'hyper' in name_low: draft['diagnoses']['hyper'] = True
            
    session['draft_profile'] = draft
    
    # Route intermediate states
    if action == 'next_2':
        session['form_step'] = 2
        return redirect('/profile?step=2')
    elif action == 'next_3':
        session['form_step'] = 3
        return redirect('/profile?step=3')
    elif action == 'prev_1':
        session['form_step'] = 1
        return redirect('/profile?step=1')
    elif action == 'prev_2':
        session['form_step'] = 2
        return redirect('/profile?step=2')
    elif action == 'submit':
        # Enforce validation bounds
        if not draft.get('name') or not draft.get('age') or not draft.get('goal'):
            return redirect('/profile?step=1')
            
        # Commit match
        session['user_profile'] = draft
        session['user_name'] = draft['name']
        session['shortlist'] = []  # Clear shortlist
        
        session['active_tab'] = 'tab-recommendations'
        return redirect('/recommendations')
        
    return redirect('/profile')

@app.route('/recommendations')
def recommendations():
    session['active_tab'] = 'tab-recommendations'
    return render_dashboard_page()

@app.route('/compare')
def compare():
    session['active_tab'] = 'tab-compare'
    return render_dashboard_page()

@app.route('/compare/toggle/<policy_id>')
def compare_toggle(policy_id):
    shortlist = session.setdefault('shortlist', [])
    user_profile = session.get('user_profile')
    draft_profile = session.get('draft_profile')
    profile = user_profile or draft_profile
    
    db_policy = next((p for p in INSURANCE_DB['policies'] if p['id'] == policy_id), None)
    if db_policy and profile:
        calc_policy = {
            **db_policy,
            'calculatedPremium': calculate_premium_for_user(db_policy, profile)
        }
        
        # Check shortlisted
        idx = next((i for i, p in enumerate(shortlist) if p['id'] == policy_id), -1)
        if idx > -1:
            shortlist.pop(idx)
        else:
            if len(shortlist) < 3:
                shortlist.append(calc_policy)
                
    session['shortlist'] = shortlist
    
    redir = request.args.get('redirect', 'recommendations')
    if redir == 'compare':
        return redirect('/compare')
    return redirect('/recommendations')

@app.route('/compare/clear')
def compare_clear():
    session['shortlist'] = []
    return redirect('/compare')

@app.route('/faq')
def faq():
    session['active_tab'] = 'tab-faq'
    return render_dashboard_page()

@app.route('/faq/ask', methods=['GET', 'POST'])
def faq_ask():
    session['active_tab'] = 'tab-faq'
    chat_history = session.setdefault('chat_history', [])
    
    query_text = ''
    preset_index = request.args.get('preset_index')
    if preset_index is not None:
        idx = int(preset_index)
        if 0 <= idx < len(INSURANCE_DB['faqs']):
            faq_item = INSURANCE_DB['faqs'][idx]
            query_text = faq_item['question']
            chat_history.append({'sender': 'user', 'text': query_text, 'timestamp': 'User Query'})
            chat_history.append({'sender': 'agent', 'text': faq_item['answer'], 'timestamp': 'Live Automated Advisor'})
    elif request.method == 'POST':
        query_text = request.form.get('query', '').strip()
        if query_text:
            chat_history.append({'sender': 'user', 'text': query_text, 'timestamp': 'User Query'})
            
            # Integrate with live OpenRouter completions API if configured
            if open_router_api_key:
                import requests
                try:
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {open_router_api_key}",
                        "HTTP-Referer": "http://localhost:3000",
                        "X-Title": "Insurance Advisory"
                    }
                    body = {
                        "model": "google/gemini-2.5-flash",
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are a highly professional, client-facing Indian Insurance Underwriting & Advisory Assistant. You explain complex IRDAI guidelines, waiting periods, co-payment policies, claim settlement ratio (CSR) data, and Section 80D/80C tax benefits in professional business English. STRICTLY AVOID using any emojis in all completions. Keep explanations highly expert-level, analytical, clear, and concise. Limit your output to 2-3 brief paragraphs."
                            },
                            {
                                "role": "user",
                                "content": query_text
                            }
                        ],
                        "max_tokens": 1500  # Increased token limit to 1500
                    }
                    print(f"Backend: Dispatching API query to OpenRouter (Gemini 2.5 Flash) with 15s timeout limit...")
                    res = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=body, timeout=15)
                    
                    if res.status_code == 200:
                        res_json = res.json()
                        answer = res_json['choices'][0]['message']['content'].strip()
                        # Strip emojis
                        import re
                        answer = re.sub(r'[\uE000-\uF8FF]|\uD83C[\uDC00-\uDFFF]|\uD83D[\uDC00-\uDFFF]|[\u2011-\u26FF]|\uD83E[\uDD10-\uDDFF]', '', answer)
                        chat_history.append({'sender': 'agent', 'text': answer, 'timestamp': 'Live AI Underwriter'})
                    elif res.status_code == 401:
                        # Clear explanation for unauthorized access
                        warning_msg = "⚠️ <strong>Live AI Connection Error (401 - Unauthorized)</strong>:<br>The OpenRouter API Key configured in your <code>.env</code> file is invalid or has expired. Operating in local database mode.<br><br>"
                        local_ans = run_local_faq_search(query_text)
                        
                        # Add tailored local answer check
                        if "I have received your custom query" in local_ans:
                            local_ans = f"I received your question: <em>\"{query_text}\"</em>. Since the live AI is currently operating in offline mode (unauthorized API key), please try typing direct keywords like <strong>\"tax\"</strong>, <strong>\"waiting period\"</strong>, <strong>\"claim\"</strong>, or <strong>\"CSR\"</strong> to search the local database."
                            
                        chat_history.append({'sender': 'agent', 'text': warning_msg + local_ans, 'timestamp': 'Live AI Advisor (Offline)'})
                        print("OpenRouter backend fail: 401 Unauthorized - Invalid API Key.")
                    else:
                        raise Exception(f"HTTP Status {res.status_code}: {res.text}")
                except Exception as e:
                    print("OpenRouter backend fail:", e)
                    warning_msg = f"⚠️ <strong>Live AI Connection Fail</strong>:<br>Could not reach the live AI server ({str(e)}). Operating in local database mode.<br><br>"
                    local_ans = run_local_faq_search(query_text)
                    if "I have received your custom query" in local_ans:
                        local_ans = f"I received your question: <em>\"{query_text}\"</em>. Since the live AI is offline, please try typing direct keywords like <strong>\"tax\"</strong>, <strong>\"waiting period\"</strong>, <strong>\"claim\"</strong>, or <strong>\"CSR\"</strong> to search the local database."
                    chat_history.append({'sender': 'agent', 'text': warning_msg + local_ans, 'timestamp': 'Live AI Advisor (Offline)'})
            else:
                local_ans = run_local_faq_search(query_text)
                chat_history.append({'sender': 'agent', 'text': local_ans, 'timestamp': 'Live AI Advisor'})
                
    session['chat_history'] = chat_history
    return redirect('/faq')

@app.route('/apply/submit', methods=['POST'])
def apply_submit():
    plan_id = request.form.get('plan_id')
    fullname = request.form.get('fullname')
    email = request.form.get('email')
    mobile = request.form.get('mobile')
    pan = request.form.get('pan')
    
    # PAN validation check format (5 letters, 4 numbers, 1 letter)
    import re
    pan_pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
    if not fullname or not email or len(mobile) != 10 or not re.match(pan_pattern, pan.upper()):
        return redirect(f'/recommendations?view_plan={plan_id}&apply_plan={plan_id}&apply_error=1')
        
    ref_code = f"IN-APP-{os.urandom(2).hex().upper()}"
    
    # Save policy application record to persistent SQLite database
    from db import save_application
    save_application(plan_id, fullname, email, mobile, pan, ref_code)
    
    return render_dashboard_page(
        active_tab='tab-recommendations',
        opened_apply_plan=next((p for p in INSURANCE_DB['policies'] if p['id'] == plan_id), None),
        apply_success=True,
        apply_ref=ref_code
    )

@app.route('/report')
def report_view():
    session['active_tab'] = 'tab-report'
    return render_dashboard_page()

@app.route('/reset')
def reset():
    session.clear()
    return redirect('/')

# --- SERVER BOOT AND TRIGGER WRAPPERS ---

def open_browser():
    webbrowser.open('http://localhost:8080/')

if __name__ == '__main__':
    # Auto launch default browser timer
    Timer(1.0, open_browser).start()
    
    print("======================================================================")
    print(" Insurance Recommender Flask Local Server (Server-Side SPA) is Active!")
    print(" Serving application at: http://localhost:8080/")
    print(" Press [Ctrl + C] in this terminal window to shut down the server.")
    print("======================================================================")
    
    # Run the Flask server
    app.run(host='127.0.0.1', port=8080, debug=False)
