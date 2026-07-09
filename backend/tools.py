from typing import List, Optional
from datetime import datetime
from langchain_core.tools import tool
from backend.database import SessionLocal
from backend.models import HCP, Product, Interaction, FollowUp

@tool
def search_hcp_tool(name_query: Optional[str] = None, specialty_query: Optional[str] = None) -> str:
    """
    Search for Healthcare Professionals (HCPs) in the database.
    Use this tool when you need to find an HCP's ID, check their specialty, clinic, or contact info.
    Either name_query or specialty_query should be provided.
    """
    db = SessionLocal()
    try:
        query = db.query(HCP)
        if name_query:
            query = query.filter(HCP.name.ilike(f"%{name_query}%"))
        if specialty_query:
            query = query.filter(HCP.specialty.ilike(f"%{specialty_query}%"))
        
        results = query.all()
        if not results:
            return "No HCPs found matching the search criteria."
        
        output = []
        for h in results:
            output.append(
                f"ID: {h.id} | Name: {h.name} | Specialty: {h.specialty} | Clinic: {h.clinic_name} | Email: {h.email} | Phone: {h.phone or 'N/A'}"
            )
        return "\n".join(output)
    except Exception as e:
        return f"Error searching HCPs: {str(e)}"
    finally:
        db.close()


@tool
def get_drug_info_tool(product_name: str) -> str:
    """
    Retrieve clinical description, therapeutic area, and prescribing information for a product (drug).
    Use this tool when the sales rep wants details on CardioShield, NeuroMax, GlycoBlock, or OncoVane.
    """
    db = SessionLocal()
    try:
        prod = db.query(Product).filter(Product.name.ilike(product_name)).first()
        if not prod:
            # list all available products to be helpful
            all_prods = db.query(Product).all()
            prod_names = ", ".join([p.name for p in all_prods])
            return f"Product '{product_name}' not found. Available products: {prod_names}"
        
        return (
            f"Product: {prod.name}\n"
            f"Therapeutic Area: {prod.therapeutic_area}\n"
            f"Description: {prod.description}\n"
            f"Prescribing Info: {prod.prescribing_info}"
        )
    except Exception as e:
        return f"Error retrieving product details: {str(e)}"
    finally:
        db.close()


@tool
def log_interaction_tool(
    hcp_id: int,
    interaction_type: str,
    summary: str,
    products_discussed: Optional[List[str]] = None,
    follow_up_required: bool = False,
    follow_up_date: Optional[str] = None,
    follow_up_notes: Optional[str] = None
) -> str:
    """
    Create a new HCP interaction log in the database.
    Parameters:
    - hcp_id: Database ID of the HCP.
    - interaction_type: 'In-person', 'Video Call', 'Email', or 'Phone Call'.
    - summary: Summary details of the interaction conversation.
    - products_discussed: List of drug names discussed (e.g. ['CardioShield', 'GlycoBlock']).
    - follow_up_required: Set to True if a follow-up action is needed.
    - follow_up_date: Date string (YYYY-MM-DD) for the follow-up, if required.
    - follow_up_notes: Description of the follow-up task, if required.
    """
    db = SessionLocal()
    try:
        # Validate HCP exists
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"Error: HCP with ID {hcp_id} does not exist. Please use search_hcp_tool first to check IDs."
        
        # Convert follow_up_date
        f_date = None
        if follow_up_required and follow_up_date:
            try:
                f_date = datetime.strptime(follow_up_date.strip(), "%Y-%m-%d").date()
            except ValueError:
                return f"Error: Invalid follow_up_date format '{follow_up_date}'. Use YYYY-MM-DD."

        prod_str = ", ".join(products_discussed) if products_discussed else ""

        # Create Interaction
        interaction = Interaction(
            hcp_id=hcp_id,
            interaction_type=interaction_type,
            summary=summary,
            products_discussed=prod_str,
            follow_up_required=follow_up_required,
            follow_up_date=f_date,
            follow_up_notes=follow_up_notes,
            status="logged",
            interaction_date=datetime.utcnow()
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        result_message = f"Successfully logged interaction ID {interaction.id} for {hcp.name}."

        # If follow-up required, schedule a FollowUp task automatically
        if follow_up_required and f_date and follow_up_notes:
            follow_up = FollowUp(
                interaction_id=interaction.id,
                hcp_id=hcp_id,
                task_description=follow_up_notes,
                due_date=f_date,
                status="pending"
            )
            db.add(follow_up)
            db.commit()
            result_message += f" Scheduled follow-up task ID {follow_up.id} due on {follow_up_date}."

        return result_message
    except Exception as e:
        db.rollback()
        return f"Error logging interaction: {str(e)}"
    finally:
        db.close()


@tool
def edit_interaction_tool(
    interaction_id: int,
    interaction_type: Optional[str] = None,
    summary: Optional[str] = None,
    products_discussed: Optional[List[str]] = None,
    follow_up_required: Optional[bool] = None,
    follow_up_date: Optional[str] = None,
    follow_up_notes: Optional[str] = None
) -> str:
    """
    Modify an existing HCP interaction log. Use this when the sales rep wants to update or correct a log.
    Parameters:
    - interaction_id: Database ID of the interaction to modify.
    - Other parameters are optional and only updated if provided.
    """
    db = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return f"Error: Interaction ID {interaction_id} not found."

        if interaction_type is not None:
            interaction.interaction_type = interaction_type
        if summary is not None:
            interaction.summary = summary
        if products_discussed is not None:
            interaction.products_discussed = ", ".join(products_discussed)
        
        if follow_up_required is not None:
            interaction.follow_up_required = follow_up_required
        
        if follow_up_date is not None:
            if follow_up_date.strip():
                try:
                    interaction.follow_up_date = datetime.strptime(follow_up_date.strip(), "%Y-%m-%d").date()
                except ValueError:
                    return f"Error: Invalid follow_up_date format '{follow_up_date}'. Use YYYY-MM-DD."
            else:
                interaction.follow_up_date = None
                
        if follow_up_notes is not None:
            interaction.follow_up_notes = follow_up_notes

        db.commit()
        db.refresh(interaction)

        hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
        hcp_name = hcp.name if hcp else "Unknown HCP"

        # Sync existing FollowUp or create if newly required
        if interaction.follow_up_required and interaction.follow_up_date and interaction.follow_up_notes:
            # Check if there is an existing follow-up
            follow_up = db.query(FollowUp).filter(FollowUp.interaction_id == interaction_id).first()
            if follow_up:
                follow_up.due_date = interaction.follow_up_date
                follow_up.task_description = interaction.follow_up_notes
            else:
                follow_up = FollowUp(
                    interaction_id=interaction_id,
                    hcp_id=interaction.hcp_id,
                    task_description=interaction.follow_up_notes,
                    due_date=interaction.follow_up_date,
                    status="pending"
                )
                db.add(follow_up)
            db.commit()
        elif not interaction.follow_up_required:
            # Delete if exists
            db.query(FollowUp).filter(FollowUp.interaction_id == interaction_id).delete()
            db.commit()

        return f"Successfully updated interaction ID {interaction_id} for {hcp_name}."
    except Exception as e:
        db.rollback()
        return f"Error editing interaction: {str(e)}"
    finally:
        db.close()


@tool
def schedule_followup_tool(
    hcp_id: int,
    task_description: str,
    due_date: str,
    interaction_id: Optional[int] = None
) -> str:
    """
    Create a standalone follow-up task / reminder for an HCP.
    Parameters:
    - hcp_id: Database ID of the HCP.
    - task_description: Details of what needs to be done.
    - due_date: ISO format date (YYYY-MM-DD).
    - interaction_id: Optional ID of the interaction that triggered this task.
    """
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"Error: HCP with ID {hcp_id} does not exist."

        try:
            d_date = datetime.strptime(due_date.strip(), "%Y-%m-%d").date()
        except ValueError:
            return f"Error: Invalid due_date format '{due_date}'. Use YYYY-MM-DD."

        follow_up = FollowUp(
            interaction_id=interaction_id,
            hcp_id=hcp_id,
            task_description=task_description,
            due_date=d_date,
            status="pending"
        )
        db.add(follow_up)
        db.commit()
        db.refresh(follow_up)

        return f"Successfully scheduled follow-up task ID {follow_up.id} for {hcp.name} due on {due_date}."
    except Exception as e:
        db.rollback()
        return f"Error scheduling follow-up: {str(e)}"
    finally:
        db.close()
