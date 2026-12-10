export interface User {
  user_id: number;
  name: string;
  email: string;
  role: 'user' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface Item {
  item_id: number;
  user_id: number;
  reporter_name?: string;
  item_type: 'lost' | 'found';
  item_name: string;
  category: string;
  description: string;
  image_url?: string;
  brand?: string;
  color?: string;
  distinctive_features?: string;
  location: string;
  latitude?: number;
  longitude?: number;
  contact_preference: string;
  reported_at: string;
  item_date: string;
  status: string;
  ai_attributes?: {
    ai_mode?: string;
    detected_category?: string;
    detected_brand?: string;
    detected_color?: string;
    physical_characteristics?: string[];
    keywords?: string[];
    visual_tags?: string[];
    dominant_image_color?: string;
    confidence?: number;
  };
  is_flagged: boolean;
  flag_reason?: string;
}

export interface MatchItemBrief {
  item_id: number;
  user_id: number;
  reporter_name: string;
  item_type: 'lost' | 'found';
  item_name: string;
  category: string;
  description: string;
  image_url?: string;
  brand?: string;
  color?: string;
  distinctive_features?: string;
  location: string;
  latitude?: number;
  longitude?: number;
  item_date: string;
  status: string;
}

export interface Match {
  match_id: number;
  lost_item_id: number;
  found_item_id: number;
  image_similarity: number;
  description_similarity: number;
  location_similarity: number;
  timestamp_similarity: number;
  overall_score: number;
  confidence_label: string;
  match_status: string;
  ai_explanation?: string;
  ai_mode: string;
  created_at: string;
  lost_item: MatchItemBrief;
  found_item: MatchItemBrief;
  verification_status?: string;
  recovery_status?: string;
}

export interface VerificationQuestion {
  id: string;
  question: string;
  hint?: string;
}

export interface Verification {
  verification_id: number;
  match_id: number;
  claimant_user_id: number;
  questions: VerificationQuestion[];
  verification_status: 'pending' | 'passed' | 'failed' | 'escalated';
  evaluation_score?: number;
  attempts: number;
  ai_reasoning?: string;
  admin_notes?: string;
  created_at: string;
}

export interface NotificationItem {
  notification_id: number;
  user_id: number;
  title: string;
  message: string;
  notification_type: string;
  related_match_id?: number;
  read_status: boolean;
  channel: string;
  created_at: string;
}

export interface RecoveryCase {
  recovery_id: number;
  match_id: number;
  recovery_status:
    | 'match_identified'
    | 'verification_pending'
    | 'ownership_verified'
    | 'recovery_scheduled'
    | 'awaiting_collection'
    | 'recovered';
  suggested_location?: string;
  meeting_spot_options: string[];
  scheduled_at?: string;
  owner_consent_contact: boolean;
  finder_consent_contact: boolean;
  owner_confirmed: boolean;
  finder_confirmed: boolean;
  confirmation_status: string;
  messages: Array<{
    sender_id: number;
    sender_name: string;
    text: string;
    timestamp: string;
  }>;
  shared_contacts?: {
    owner_name: string;
    owner_email: string;
    finder_name: string;
    finder_email: string;
  };
  completed_at?: string;
  lost_item?: MatchItemBrief;
  found_item?: MatchItemBrief;
}

export interface AgentEvent {
  event_id: number;
  agent_name: string;
  event_type: string;
  summary: string;
  created_at: string;
}
