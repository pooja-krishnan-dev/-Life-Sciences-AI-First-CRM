import sys
import os

# Adjust path to import backend modules correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.agent import process_agent_chat
from backend.seed import seed_db
from backend.database import SessionLocal
from backend.models import Interaction, FollowUp, HCP

def run_tests():
    print("=== STARTING LANGGRAPH AGENT INTEGRATION TESTS ===")
    
    # 1. Reset and seed database
    print("\n[Step 1] Initializing and seeding the SQLite database...")
    seed_db()
    
    # 2. Test search_hcp_tool
    print("\n[Step 2] Testing search_hcp_tool...")
    res = process_agent_chat("search Chen", hcp_id=None, history=[])
    print(f"Agent response:\n{res['reply']}")
    print(f"Tool called: {res['tool_called']}")
    
    # 3. Test get_drug_info_tool
    print("\n[Step 3] Testing get_drug_info_tool...")
    res = process_agent_chat("info CardioShield", hcp_id=None, history=[])
    print(f"Agent response:\n{res['reply']}")
    print(f"Tool called: {res['tool_called']}")
    
    # 4. Test log_interaction_tool (incorporates entity extraction)
    print("\n[Step 4] Testing log_interaction_tool...")
    # Dr. Robert Chen is ID 1 in standard seeding
    note = "Had an In-person meeting with Dr. Robert Chen. We discussed CardioShield. He loved the clinical data. Follow up next week on 2026-07-16 to deliver full prescribing brochures."
    res = process_agent_chat(note, hcp_id=1, history=[])
    print(f"Agent response:\n{res['reply']}")
    print(f"Tool called: {res['tool_called']}")
    print(f"Extracted data: {res['extracted_data']}")
    
    # Let's inspect the database to see if it logged it
    db = SessionLocal()
    try:
        interactions = db.query(Interaction).filter(Interaction.hcp_id == 1).all()
        print(f"Database contains {len(interactions)} interactions for Dr. Chen.")
        for idx, inter in enumerate(interactions):
            print(f"  - Interaction {inter.id}: {inter.interaction_type} | Discussed: {inter.products_discussed} | Date: {inter.interaction_date}")
            print(f"    Summary: {inter.summary[:80]}...")
            
        followups = db.query(FollowUp).filter(FollowUp.hcp_id == 1).all()
        print(f"Database contains {len(followups)} follow-ups for Dr. Chen.")
        for f in followups:
            print(f"  - Follow-up {f.id}: Due {f.due_date} | Task: {f.task_description} | Status: {f.status}")
    finally:
        db.close()

    # 5. Test edit_interaction_tool
    print("\n[Step 5] Testing edit_interaction_tool...")
    edit_msg = "edit interaction 3 change summary to 'Met Dr. Chen at his cardiology clinic. Discussed CardioShield efficacy and safety. Follow up required.'"
    res = process_agent_chat(edit_msg, hcp_id=1, history=[])
    print(f"Agent response:\n{res['reply']}")
    print(f"Tool called: {res['tool_called']}")
    
    # Check the database edit
    db = SessionLocal()
    try:
        updated_inter = db.query(Interaction).filter(Interaction.id == 3).first()
        if updated_inter:
            print(f"Database Interaction 3 updated summary: '{updated_inter.summary}'")
        else:
            print("Interaction 3 not found.")
    finally:
        db.close()

    # 6. Test schedule_followup_tool (standalone follow-up)
    print("\n[Step 6] Testing schedule_followup_tool...")
    schedule_msg = "schedule a follow-up for next week on 2026-07-16 to email NeuroMax patient package inserts"
    res = process_agent_chat(schedule_msg, hcp_id=1, history=[])
    print(f"Agent response:\n{res['reply']}")
    print(f"Tool called: {res['tool_called']}")
    
    # Check database
    db = SessionLocal()
    try:
        followups = db.query(FollowUp).filter(FollowUp.hcp_id == 1).all()
        print(f"Database contains {len(followups)} follow-ups for Dr. Chen.")
        for f in followups:
            print(f"  - Follow-up {f.id}: Due {f.due_date} | Task: {f.task_description} | Status: {f.status} | Interaction ID: {f.interaction_id}")
    finally:
        db.close()
        
    print("\n=== Integration Tests Complete ===")

if __name__ == "__main__":
    run_tests()
