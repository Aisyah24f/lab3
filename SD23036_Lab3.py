import json
from typing import List, Dict, Any, Tuple
import operator
import streamlit as st

# ==========================================================
# 1) Core Rule Engine Logic (Inference Engine)
# ==========================================================

# Map operators to Python functions
OPS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
}

# -----------------
# SCHOLARSHIP RULES (Knowledge Base) - EXACT JSON PROVIDED BY USER
# -----------------
DEFAULT_RULES: List[Dict[str, Any]] = [
    {
        "name": "Top merit candidate",
        "priority": 100,
        "conditions": [
            ["cgpa", ">=", 3.7],
            ["co_curricular_score", ">=", 80],
            ["family_income", "<=", 8000],
            ["disciplinary_actions", "==", 0]
        ],
        "action": {
            "decision": "AWARD_FULL",
            "reason": "Excellent academic & co-curricular performance, with acceptable need"
        }
    },
    {
        "name": "Good candidate - partial scholarship",
        "priority": 80,
        "conditions": [
            ["cgpa", ">=", 3.3],
            ["co_curricular_score", ">=", 60],
            ["family_income", "<=", 12000],
            ["disciplinary_actions", "<=", 1]
        ],
        "action": {
            "decision": "AWARD_PARTIAL",
            "reason": "Good academic & involvement record with moderate need"
        }
    },
    {
        "name": "Need-based review",
        "priority": 70,
        "conditions": [
            ["cgpa", ">=", 2.5],
            ["family_income", "<=", 4000]
        ],
        "action": {
            "decision": "REVIEW",
            "reason": "High need but borderline academic score"
        }
    },
    {
        "name": "Low CGPA – not eligible",
        "priority": 95,
        "conditions": [
            ["cgpa", "<", 2.5]
        ],
        "action": {
            "decision": "REJECT",
            "reason": "CGPA below minimum scholarship requirement"
        }
    },
    {
        "name": "Serious disciplinary record",
        "priority": 90,
        "conditions": [
            ["disciplinary_actions", ">=", 2]
        ],
        "action": {
            "decision": "REJECT",
            "reason": "Too many disciplinary records"
        }
    }
]

def evaluate_condition(facts: Dict[str, Any], cond: List[Any]) -> bool:
    """Evaluate a single condition: [field, op, value]."""
    if len(cond) != 3:
        return False
    field, op, value = cond
    
    # Check if the fact exists and the operator is valid
    if field not in facts or op not in OPS:
        return False
        
    try:
        # Perform the comparison operation
        return OPS[op](facts[field], value)
    except Exception:
        # Safely handle type mismatch errors 
        return False

def rule_matches(facts: Dict[str, Any], rule: Dict[str, Any]) -> bool:
    """All conditions must be true (AND logic)."""
    return all(evaluate_condition(facts, c) for c in rule.get("conditions", []))

def run_rules(facts: Dict[str, Any], rules: List[Dict[str, Any]]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Inference Engine: Finds all fired rules and returns the action of the highest priority rule.
    Returns (best_action, fired_rules).
    """
    # 1. Forward Chaining: Find all rules that match the current facts
    fired = [r for r in rules if rule_matches(facts, r)]
    
    if not fired:
        # Default action if no rule matches
        return ({"decision": "REVIEW", "reason": "No specific eligibility rule matched. Needs manual review."}, [])

    # 2. Conflict Resolution: Sort by priority, highest first
    fired_sorted = sorted(fired, key=lambda r: r.get("priority", 0), reverse=True)
    
    # 3. Execution: Get the action from the highest priority rule
    best = fired_sorted[0].get("action", {"decision": "REVIEW", "reason": "Matched rule has no defined action."})
    
    return best, fired_sorted

# ==========================================================
# 2) Streamlit UI (Web App Deployment)
# ==========================================================

st.set_page_config(page_title="Scholarship Rule Engine", page_icon="🎓", layout="wide")
st.title("🎓 Rule-Based Scholarship Eligibility System")
st.caption("A decision support tool using rules defined in JSON. The highest priority rule that matches the facts determines the final decision.")

with st.sidebar:
    st.header("Applicant Facts")
    
    # Input fields for student facts, corresponding to the facts used in the rules
    cgpa = st.number_input("CGPA", min_value=0.0, max_value=4.0, step=0.01, value=3.75)
    co_curricular_score = st.number_input("Co-Curricular Score (0-100)", min_value=0, max_value=100, step=1, value=85)
    family_income = st.number_input("Family Monthly Income (MYR)", min_value=0, step=100, value=7500)
    disciplinary_actions = st.slider("Disciplinary Actions Count", min_value=0, max_value=5, step=1, value=0)
    
    st.divider()
    st.header("Rules (JSON) - Knowledge Base")
    st.caption("The rules below are directly from the provided JSON.") 
    
    default_json = json.dumps(DEFAULT_RULES, indent=2)
    # The rules are loaded from the variable, but displayed here for transparency/editing
    rules_text = st.text_area("Scholarship Rules JSON", value=default_json, height=450)

    run = st.button("🚀 Evaluate Eligibility", type="primary")

# --- Prepare Facts ---
facts = {
    "cgpa": float(cgpa),
    "co_curricular_score": int(co_curricular_score),
    "family_income": int(family_income),
    "disciplinary_actions": int(disciplinary_actions),
}

st.subheader("Applicant Facts")
st.json(facts)

# --- Parse Rules (Uses provided rules, but validates the JSON structure) ---
try:
    rules = json.loads(rules_text)
    assert isinstance(rules, list), "Rules must be a JSON array"
except Exception as e:
    st.error(f"❌ Invalid rules JSON format. Using default rules. Details: {e}")
    rules = DEFAULT_RULES

st.subheader("Active Rules (Knowledge Base)")
with st.expander("Show/Hide Rule Definitions", expanded=False):
    st.code(json.dumps(rules, indent=2), language="json")

st.divider()

# --- Run Evaluation ---
if run:
    action, fired = run_rules(facts, rules)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Final Decision")
        
        decision = action.get("decision", "REVIEW")
        reason = action.get("reason", "N/A")

        # Display decision with appropriate styling
        if "AWARD" in decision:
            st.success(f"**{decision}** — {reason}")
        elif decision == "REJECT":
            st.error(f"**{decision}** — {reason}")
        else:
            st.warning(f"**{decision}** — {reason}")
            
        st.markdown(f"**Reason:** *{reason}*")

    with col2:
        st.subheader("Matched Rules (Inference Engine Trace)")
        if not fired:
            st.info("No rules matched the applicant's profile.")
        else:
            st.markdown("The following rules were triggered, ordered by **Priority**:")
            for i, r in enumerate(fired, start=1):
                # Highlight the rule that set the final decision
                if i == 1:
                    st.markdown(f"**🥇 {i}. {r.get('name','(unnamed)')}** | Priority={r.get('priority',0)} (FINAL DECISION)")
                else:
                    st.markdown(f"**{i}. {r.get('name','(unnamed)')}** | Priority={r.get('priority',0)}")

                st.caption(f"Action: {r.get('action',{}).get('reason')}")
                with st.expander("Show Conditions"):
                    for cond in r.get("conditions", []):
                        st.code(f"IF {cond[0]} {cond[1]} {cond[2]}")

else:
    st.info("Set applicant facts and rules in the sidebar, then click **Evaluate Eligibility** to run the rule engine.")