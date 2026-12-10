import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from . import ai_engine
from .config import settings
from .models import (
    AgentEvent,
    Item,
    Match,
    Notification,
    Recovery,
    SystemConfig,
    User,
    Verification,
)
from .security import encrypt_sensitive_json, decrypt_sensitive_json, record_audit_log


def _log_agent_event(
    db: Session,
    agent_name: str,
    event_type: str,
    summary: str,
    details: Optional[Dict[str, Any]] = None,
    related_item_id: Optional[int] = None,
    related_match_id: Optional[int] = None,
) -> AgentEvent:
    ev = AgentEvent(
        agent_name=agent_name,
        event_type=event_type,
        summary=summary,
        details_json=json.dumps(details or {}),
        related_item_id=related_item_id,
        related_match_id=related_match_id,
    )
    db.add(ev)
    db.flush()
    return ev


def get_system_config(db: Session) -> SystemConfig:
    cfg = db.query(SystemConfig).first()
    if not cfg:
        cfg = SystemConfig(
            image_weight=0.35,
            description_weight=0.30,
            location_weight=0.20,
            time_weight=0.15,
            very_strong_threshold=90.0,
            high_threshold=75.0,
            possible_threshold=50.0,
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


class ReportAnalysisAgent:
    """Agent 1: Analyze uploaded images & descriptions, extract attributes, store structured embeddings."""

    NAME = "Report Analysis Agent"

    @classmethod
    def run(cls, db: Session, item: Item) -> Dict[str, Any]:
        nlp_attrs = ai_engine.extract_nlp_attributes(
            item_name=item.item_name,
            description=item.description,
            category=item.category,
            brand=item.brand,
            color=item.color,
            distinctive_features=item.distinctive_features,
        )
        img_sig = ai_engine.analyze_image_file(
            item.image_url,
            fallback_text=f"{item.item_name} {item.description} {item.distinctive_features or ''}",
        )
        combined_text = " ".join(
            filter(
                None,
                [
                    item.item_name,
                    item.category,
                    item.brand,
                    item.color,
                    item.description,
                    item.distinctive_features,
                    item.location,
                ],
            )
        )
        emb = ai_engine.compute_text_embedding(combined_text)

        merged_attrs = {
            **nlp_attrs,
            "visual_tags": img_sig.get("visual_tags", []),
            "dominant_image_color": img_sig.get("dominant_color", "Unknown"),
            "has_image": img_sig.get("has_image", False),
        }
        item.ai_attributes_json = json.dumps(merged_attrs)
        item.embedding_json = json.dumps(emb)
        item.image_signature_json = json.dumps(img_sig)
        if not item.brand and nlp_attrs["detected_brand"] != "Unspecified":
            item.brand = nlp_attrs["detected_brand"]
        if not item.color and nlp_attrs["detected_color"] != "Unspecified":
            item.color = nlp_attrs["detected_color"]
        db.flush()

        _log_agent_event(
            db,
            cls.NAME,
            "item_analyzed",
            f"Analyzed {item.item_type} report '{item.item_name}' ({settings.ai_mode} AI mode)",
            details=merged_attrs,
            related_item_id=item.item_id,
        )
        return merged_attrs


class FraudDetectionAgent:
    """Agent 6: Detect duplicates, inconsistent reports, and repeated failed verification attempts."""

    NAME = "Fraud Detection Agent"

    @classmethod
    def inspect_new_report(cls, db: Session, item: Item) -> bool:
        existing_same_user = (
            db.query(Item)
            .filter(
                Item.user_id == item.user_id,
                Item.item_type == item.item_type,
                Item.item_id != item.item_id,
                Item.status != "closed",
            )
            .all()
        )
        emb_new = json.loads(item.embedding_json or "[]")
        for other in existing_same_user:
            emb_other = json.loads(other.embedding_json or "[]")
            sim = ai_engine.compute_description_similarity(
                emb_new,
                emb_other,
                f"{item.item_name} {item.description}",
                f"{other.item_name} {other.description}",
                item.category,
                other.category,
            )
            if sim >= 90.0 and item.location.lower() == other.location.lower():
                item.is_flagged = True
                item.flag_reason = (
                    f"Potential duplicate report detected (90%+ semantic similarity with Report #{other.item_id})."
                )
                _log_agent_event(
                    db,
                    cls.NAME,
                    "duplicate_flagged",
                    f"Flagged duplicate {item.item_type} report '{item.item_name}'",
                    details={"duplicate_of": other.item_id, "similarity": sim},
                    related_item_id=item.item_id,
                )
                record_audit_log(
                    db,
                    action="FRAUD_DUPLICATE_FLAGGED",
                    details=item.flag_reason,
                    user_id=item.user_id,
                    severity="warning",
                )
                return True

        _log_agent_event(
            db,
            cls.NAME,
            "report_cleared",
            f"Cleared report '{item.item_name}' — no duplicate or anomaly signals.",
            related_item_id=item.item_id,
        )
        return False

    @classmethod
    def inspect_verification_attempt(cls, db: Session, verification: Verification, match: Match) -> None:
        if verification.attempts >= 2 and verification.verification_status in ("failed", "escalated"):
            verification.verification_status = "escalated"
            match.match_status = "escalated"
            reason = (
                f"Fraud Detection Agent escalated Match #{match.match_id} after "
                f"{verification.attempts} low-confidence verification attempts."
            )
            verification.admin_notes = reason
            _log_agent_event(
                db,
                cls.NAME,
                "claim_escalated",
                reason,
                details={"attempts": verification.attempts, "score": verification.evaluation_score},
                related_match_id=match.match_id,
            )
            record_audit_log(
                db,
                action="FRAUD_VERIFICATION_ESCALATED",
                details=reason,
                user_id=verification.claimant_user_id,
                severity="high",
            )


class NotificationAgent:
    """Agent 4: Persist and dispatch notifications to relevant users."""

    NAME = "Notification Agent"

    @classmethod
    def notify(
        cls,
        db: Session,
        user_id: int,
        title: str,
        message: str,
        notification_type: str,
        related_match_id: Optional[int] = None,
        channel: str = "in_app + email_sim",
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_match_id=related_match_id,
            channel=channel,
            read_status=False,
        )
        db.add(notif)
        db.flush()
        _log_agent_event(
            db,
            cls.NAME,
            "notification_dispatched",
            f"Notified User #{user_id}: {title}",
            details={"type": notification_type, "channel": channel},
            related_match_id=related_match_id,
        )
        return notif


class MatchingAgent:
    """Agent 2: Compare opposite-type reports, score on 35/30/20/15 weights, and trigger notifications."""

    NAME = "Matching Agent"

    @classmethod
    def run_for_item(cls, db: Session, item: Item) -> List[Match]:
        cfg = get_system_config(db)
        opposite_type = "found" if item.item_type == "lost" else "lost"
        candidates = (
            db.query(Item)
            .filter(Item.item_type == opposite_type, Item.status.notin_(["recovered", "closed"]))
            .all()
        )
        created_or_updated: List[Match] = []

        emb_item = json.loads(item.embedding_json or "[]")
        sig_item = json.loads(item.image_signature_json or "{}")

        for cand in candidates:
            if cand.user_id == item.user_id:
                # Skip matching a user's own lost & found report against themselves unless admin test
                continue
            lost_item = item if item.item_type == "lost" else cand
            found_item = cand if item.item_type == "lost" else item

            emb_lost = emb_item if item.item_type == "lost" else json.loads(cand.embedding_json or "[]")
            emb_found = json.loads(cand.embedding_json or "[]") if item.item_type == "lost" else emb_item
            sig_lost = sig_item if item.item_type == "lost" else json.loads(cand.image_signature_json or "{}")
            sig_found = json.loads(cand.image_signature_json or "{}") if item.item_type == "lost" else sig_item

            img_score = ai_engine.compute_image_similarity(sig_lost, sig_found, lost_item, found_item)
            desc_score = ai_engine.compute_description_similarity(
                emb_lost,
                emb_found,
                f"{lost_item.item_name} {lost_item.description} {lost_item.distinctive_features or ''}",
                f"{found_item.item_name} {found_item.description} {found_item.distinctive_features or ''}",
                lost_item.category,
                found_item.category,
            )
            loc_score = ai_engine.compute_location_similarity(
                lost_item.location,
                lost_item.latitude,
                lost_item.longitude,
                found_item.location,
                found_item.latitude,
                found_item.longitude,
            )
            time_score = ai_engine.compute_timestamp_similarity(lost_item.item_date, found_item.item_date)

            overall = round(
                img_score * cfg.image_weight
                + desc_score * cfg.description_weight
                + loc_score * cfg.location_weight
                + time_score * cfg.time_weight,
                1,
            )
            if overall < 40.0:
                continue

            label = ai_engine.classify_score(overall, cfg)
            existing = (
                db.query(Match)
                .filter(Match.lost_item_id == lost_item.item_id, Match.found_item_id == found_item.item_id)
                .first()
            )
            explanation = (
                f"Simulated AI Match ({settings.ai_mode} mode): Visual similarity {img_score}%, "
                f"semantic NLP {desc_score}%, location proximity {loc_score}%, temporal alignment {time_score}%."
            )
            if existing:
                existing.image_similarity = img_score
                existing.description_similarity = desc_score
                existing.location_similarity = loc_score
                existing.timestamp_similarity = time_score
                existing.overall_score = overall
                existing.confidence_label = label
                existing.ai_explanation = explanation
                match_obj = existing
            else:
                match_obj = Match(
                    lost_item_id=lost_item.item_id,
                    found_item_id=found_item.item_id,
                    image_similarity=img_score,
                    description_similarity=desc_score,
                    location_similarity=loc_score,
                    timestamp_similarity=time_score,
                    overall_score=overall,
                    confidence_label=label,
                    match_status="pending",
                    ai_explanation=explanation,
                )
                db.add(match_obj)
                db.flush()

                # Create initial Recovery tracking record
                rec = Recovery(
                    match_id=match_obj.match_id,
                    recovery_status="match_identified",
                    meeting_spot_options_json=json.dumps(ai_engine.SAFE_MEETING_SPOTS),
                    messages_json=json.dumps([]),
                )
                db.add(rec)

                # Mark items matched if high score
                if overall >= cfg.possible_threshold:
                    if lost_item.status == "active":
                        lost_item.status = "matched"
                    if found_item.status == "active":
                        found_item.status = "matched"

                # Notify both users when match meets threshold
                if overall >= cfg.possible_threshold:
                    NotificationAgent.notify(
                        db,
                        user_id=lost_item.user_id,
                        title=f"{label} Found ({overall}%)",
                        message=(
                            f"FindIt AI found a {overall}% match for your lost '{lost_item.item_name}' "
                            f"near {found_item.location}. Initiate ownership verification to proceed."
                        ),
                        notification_type="new_match",
                        related_match_id=match_obj.match_id,
                    )
                    NotificationAgent.notify(
                        db,
                        user_id=found_item.user_id,
                        title=f"Potential Owner Matched ({overall}%)",
                        message=(
                            f"Your found item '{found_item.item_name}' matched a lost report ({overall}% confidence). "
                            "Await private ownership verification."
                        ),
                        notification_type="new_match",
                        related_match_id=match_obj.match_id,
                    )

            created_or_updated.append(match_obj)

        created_or_updated.sort(key=lambda m: m.overall_score, reverse=True)
        _log_agent_event(
            db,
            cls.NAME,
            "matching_completed",
            f"Evaluated {len(candidates)} candidate(s) for '{item.item_name}'; produced {len(created_or_updated)} match(es).",
            related_item_id=item.item_id,
        )
        return created_or_updated


class OwnershipVerificationAgent:
    """Agent 3: Generate private questions, encrypt answers, evaluate claims safely."""

    NAME = "Ownership Verification Agent"

    @classmethod
    def initiate(cls, db: Session, match: Match, claimant_user_id: int) -> Verification:
        existing = (
            db.query(Verification)
            .filter(Verification.match_id == match.match_id, Verification.claimant_user_id == claimant_user_id)
            .first()
        )
        if existing:
            return existing

        questions, expected_answers = ai_engine.generate_verification_challenge(match.lost_item, match.found_item)
        encrypted = encrypt_sensitive_json(expected_answers)

        ver = Verification(
            match_id=match.match_id,
            claimant_user_id=claimant_user_id,
            questions=json.dumps(questions),
            encrypted_answers=encrypted,
            verification_status="pending",
            attempts=0,
        )
        db.add(ver)
        match.match_status = "verification_requested"
        if match.recovery:
            match.recovery.recovery_status = "verification_pending"
        db.flush()

        NotificationAgent.notify(
            db,
            user_id=claimant_user_id,
            title="Ownership Verification Required",
            message=(
                f"Answer {len(questions)} private AI verification questions for '{match.lost_item.item_name}' "
                "to confirm ownership."
            ),
            notification_type="verification_required",
            related_match_id=match.match_id,
        )
        _log_agent_event(
            db,
            cls.NAME,
            "verification_initiated",
            f"Generated {len(questions)} encrypted verification questions for Match #{match.match_id}.",
            related_match_id=match.match_id,
        )
        return ver

    @classmethod
    def evaluate(cls, db: Session, verification: Verification, submitted_answers: List[Dict[str, str]]) -> Verification:
        match = verification.match
        expected = decrypt_sensitive_json(verification.encrypted_answers)
        score, status, reasoning = ai_engine.evaluate_verification_answers(
            submitted_answers, expected, match.lost_item, match.found_item
        )
        verification.submitted_answers = json.dumps(submitted_answers)
        verification.evaluation_score = score
        verification.attempts += 1
        verification.verification_status = status
        verification.ai_reasoning = reasoning

        if status == "passed":
            match.match_status = "verified"
            match.lost_item.status = "verified"
            match.found_item.status = "verified"
            if match.recovery:
                match.recovery.recovery_status = "ownership_verified"
                match.recovery.suggested_location = ai_engine.SAFE_MEETING_SPOTS[0]
            NotificationAgent.notify(
                db,
                user_id=match.lost_item.user_id,
                title="Ownership Verified!",
                message=f"Ownership verified ({score}%) for '{match.lost_item.item_name}'. Coordinate safe pickup now.",
                notification_type="verification_result",
                related_match_id=match.match_id,
            )
            NotificationAgent.notify(
                db,
                user_id=match.found_item.user_id,
                title="Owner Verified — Ready for Handoff",
                message=f"Claimant passed AI verification ({score}%) for '{match.found_item.item_name}'.",
                notification_type="verification_result",
                related_match_id=match.match_id,
            )
        elif status == "escalated":
            match.match_status = "escalated"
            NotificationAgent.notify(
                db,
                user_id=verification.claimant_user_id,
                title="Claim Escalated for Admin Review",
                message=f"Your verification for '{match.lost_item.item_name}' ({score}%) requires administrator review.",
                notification_type="verification_result",
                related_match_id=match.match_id,
            )
        else:
            NotificationAgent.notify(
                db,
                user_id=verification.claimant_user_id,
                title="Verification Did Not Pass",
                message=f"Verification confidence was {score}%. Review your details carefully; repeated misses trigger security review.",
                notification_type="verification_result",
                related_match_id=match.match_id,
            )

        FraudDetectionAgent.inspect_verification_attempt(db, verification, match)
        _log_agent_event(
            db,
            cls.NAME,
            "verification_evaluated",
            f"Evaluated Match #{match.match_id} attempt #{verification.attempts}: {verification.verification_status} ({score}%).",
            details={"score": score, "status": verification.verification_status},
            related_match_id=match.match_id,
        )
        return verification


class RecoveryCoordinationAgent:
    """Agent 5: Facilitate safe meetup scheduling, relay chat, consent-based contact reveal, and closure."""

    NAME = "Recovery Coordination Agent"

    @classmethod
    def schedule(cls, db: Session, recovery: Recovery, location: str, scheduled_at: datetime, actor_id: int) -> Recovery:
        recovery.suggested_location = location
        recovery.scheduled_at = scheduled_at
        recovery.recovery_status = "recovery_scheduled"
        match = recovery.match
        match.lost_item.status = "recovering"
        match.found_item.status = "recovering"
        db.flush()

        for uid in {match.lost_item.user_id, match.found_item.user_id}:
            NotificationAgent.notify(
                db,
                user_id=uid,
                title="Recovery Meetup Scheduled",
                message=f"Handoff scheduled at '{location}' for {scheduled_at.strftime('%b %d, %Y %H:%M UTC')}.",
                notification_type="recovery_update",
                related_match_id=match.match_id,
            )
        _log_agent_event(
            db,
            cls.NAME,
            "recovery_scheduled",
            f"Scheduled safe handoff for Match #{match.match_id} at {location}.",
            related_match_id=match.match_id,
        )
        record_audit_log(db, action="RECOVERY_SCHEDULED", details=f"Match #{match.match_id} at {location}", user_id=actor_id)
        return recovery

    @classmethod
    def confirm_handoff(cls, db: Session, recovery: Recovery, actor_id: int) -> Recovery:
        match = recovery.match
        if actor_id == match.lost_item.user_id:
            recovery.owner_confirmed = True
        elif actor_id == match.found_item.user_id:
            recovery.finder_confirmed = True

        if recovery.owner_confirmed and recovery.finder_confirmed:
            recovery.recovery_status = "recovered"
            recovery.confirmation_status = "both_confirmed"
            recovery.completed_at = datetime.now(timezone.utc)
            match.match_status = "recovered"
            match.lost_item.status = "recovered"
            match.found_item.status = "recovered"
            for uid in {match.lost_item.user_id, match.found_item.user_id}:
                NotificationAgent.notify(
                    db,
                    user_id=uid,
                    title="Item Successfully Recovered!",
                    message=f"Case closed: '{match.lost_item.item_name}' confirmed recovered by both parties.",
                    notification_type="recovery_update",
                    related_match_id=match.match_id,
                )
            _log_agent_event(
                db,
                cls.NAME,
                "case_closed_recovered",
                f"Match #{match.match_id} confirmed RECOVERED by both parties.",
                related_match_id=match.match_id,
            )
        else:
            recovery.recovery_status = "awaiting_collection"
            recovery.confirmation_status = "one_party_confirmed"
            other_id = (
                match.found_item.user_id if actor_id == match.lost_item.user_id else match.lost_item.user_id
            )
            NotificationAgent.notify(
                db,
                user_id=other_id,
                title="Collection Confirmation Pending",
                message=f"The other party confirmed handoff for '{match.lost_item.item_name}'. Please confirm receipt/handoff.",
                notification_type="collection_reminder",
                related_match_id=match.match_id,
            )
        db.flush()
        return recovery
