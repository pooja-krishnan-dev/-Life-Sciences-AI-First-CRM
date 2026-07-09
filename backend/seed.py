import sys
import os
from datetime import datetime, timedelta

# Adjust path to import backend modules correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import SessionLocal, engine, Base
from backend.models import HCP, Product, Interaction, FollowUp

def seed_db():
    print("Re-creating database tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # 1. Seed Products
        products = [
            Product(
                name="CardioShield",
                therapeutic_area="Cardiology",
                description="Next-generation selective beta-blocker designed to treat severe hypertension and chronic congestive heart failure. Helps reduce clinical mortality.",
                prescribing_info="Recommended dose: 5mg or 10mg once daily in the morning. Contraindications: Severe bradycardia, second/third-degree heart block, cardiogenic shock, asthma."
            ),
            Product(
                name="NeuroMax",
                therapeutic_area="Neurology",
                description="Novel neurotransmitter modulator for slowing progression of cognitive decline and mild-to-moderate Alzheimer's disease.",
                prescribing_info="Initial dose: 5mg orally once daily. Can titrate up to 10mg once daily after 4 weeks. Key adverse events: Nausea, dizziness, headache. Assess renal function."
            ),
            Product(
                name="GlycoBlock",
                therapeutic_area="Endocrinology",
                description="A highly effective dual-action oral anti-hyperglycemic drug for Type-2 Diabetes Mellitus, enhancing insulin sensitivity and reducing hepatic glucose output.",
                prescribing_info="Standard dosage: 500mg or 1000mg twice daily with breakfast and dinner. Contraindicated in severe renal impairment (eGFR < 30 mL/min/1.73 m²)."
            ),
            Product(
                name="OncoVane",
                therapeutic_area="Oncology",
                description="Targeted tyrosine kinase inhibitor indicated for the treatment of patients with metastatic epidermal growth factor receptor (EGFR) mutation-positive non-small cell lung cancer (NSCLC).",
                prescribing_info="Dose: 150mg orally once daily on an empty stomach (at least 1 hour before or 2 hours after food). Side effects: Diarrhea, rash, nail disorders, fatigue."
            )
        ]
        db.add_all(products)
        db.commit()
        print(f"Seeded {len(products)} products.")

        # 2. Seed HCPs
        hcps = [
            HCP(
                name="Dr. Robert Chen",
                specialty="Cardiology",
                clinic_name="Heart & Vascular Center of Excellence",
                email="robert.chen@hvc.org",
                phone="+1-555-0192"
            ),
            HCP(
                name="Dr. Sarah Jenkins",
                specialty="Oncology",
                clinic_name="Metropolitan Cancer Care Clinic",
                email="sjenkins@metrocancer.com",
                phone="+1-555-0144"
            ),
            HCP(
                name="Dr. Amit Patel",
                specialty="Endocrinology",
                clinic_name="Diabetes & Metabolic Care Group",
                email="apatel@dmcare.org",
                phone="+1-555-0121"
            ),
            HCP(
                name="Dr. Emily Ross",
                specialty="Neurology",
                clinic_name="Synapse Neurology Institute",
                email="emily.ross@synapseneuro.com",
                phone="+1-555-0177"
            ),
            HCP(
                name="Dr. Lisa Adams",
                specialty="Pediatrics",
                clinic_name="St. Jude Family Pediatric Hospital",
                email="lisa.adams@stjudepeds.org",
                phone="+1-555-0115"
            )
        ]
        db.add_all(hcps)
        db.commit()
        print(f"Seeded {len(hcps)} Healthcare Professionals.")

        # 3. Seed some past interactions and follow-ups
        past_interactions = [
            Interaction(
                hcp_id=hcps[0].id, # Dr. Robert Chen
                interaction_date=datetime.utcnow() - timedelta(days=10),
                interaction_type="In-person",
                summary="Presented Phase III clinical data for CardioShield. Dr. Chen showed keen interest in the heart failure hospitalization rate reduction. He requested a couple of clinical reprints.",
                products_discussed="CardioShield",
                follow_up_required=True,
                follow_up_date=(datetime.utcnow() - timedelta(days=5)).date(),
                follow_up_notes="Deliver clinical reprint brochures to his office secretary.",
                status="logged"
            ),
            Interaction(
                hcp_id=hcps[2].id, # Dr. Amit Patel
                interaction_date=datetime.utcnow() - timedelta(days=4),
                interaction_type="Video Call",
                summary="Discussed GlycoBlock prescribing guidelines for patients with moderate renal impairment. Dr. Patel mentioned he is currently prescribing it to 15 patients and seeing good HbA1c reductions.",
                products_discussed="GlycoBlock",
                follow_up_required=False,
                status="logged"
            )
        ]
        db.add_all(past_interactions)
        db.commit()
        
        # Add FollowUps
        follow_ups = [
            FollowUp(
                interaction_id=past_interactions[0].id,
                hcp_id=hcps[0].id,
                task_description="Deliver CardioShield clinical trial reprint brochures.",
                due_date=(datetime.utcnow() - timedelta(days=5)).date(),
                status="completed"
            ),
            FollowUp(
                interaction_id=None,
                hcp_id=hcps[2].id,
                task_description="Email GlycoBlock patient savings card digital PDF.",
                due_date=(datetime.utcnow() + timedelta(days=3)).date(),
                status="pending"
            )
        ]
        db.add_all(follow_ups)
        db.commit()
        print("Seeded baseline interactions and follow-up tasks.")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
