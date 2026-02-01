/**
 * RenoveJá+ - Tipos Compartilhados
 * Definições de tipos TypeScript para frontend e integrações
 */

// ============== USER ==============

export type UserRole = 'patient' | 'doctor' | 'nurse' | 'admin';

export interface User {
  id: string;
  name: string;
  email: string;
  phone?: string;
  cpf?: string;
  role: UserRole;
  avatar_url?: string;
  birth_date?: string;
  address?: Address;
  push_token?: string;
  active?: boolean;
  created_at?: string;
  updated_at?: string;
  doctor_profile?: DoctorProfile;
  nurse_profile?: NurseProfile;
}

export interface Address {
  street?: string;
  number?: string;
  complement?: string;
  neighborhood?: string;
  city?: string;
  state?: string;
  zip_code?: string;
}

export interface DoctorProfile {
  id: string;
  user_id: string;
  crm: string;
  crm_state: string;
  specialty: string;
  bio?: string;
  rating?: number;
  total_consultations?: number;
  available?: boolean;
  max_concurrent_cases?: number;
  created_at?: string;
}

export interface NurseProfile {
  id: string;
  user_id: string;
  coren: string;
  coren_state: string;
  specialty?: string;
  bio?: string;
  total_triages?: number;
  available?: boolean;
  created_at?: string;
}

// ============== REQUEST ==============

export type RequestType = 'prescription' | 'exam' | 'consultation';

export type RequestStatus =
  | 'submitted'
  | 'pending'
  | 'pending_payment'
  | 'in_nursing_review'
  | 'approved_by_nursing_pending_payment'
  | 'in_review'
  | 'in_medical_review'
  | 'analyzing'
  | 'approved_pending_payment'
  | 'approved'
  | 'rejected'
  | 'paid'
  | 'signed'
  | 'delivered'
  | 'completed'
  | 'in_progress';

export type PrescriptionType = 'simple' | 'controlled' | 'blue';

export interface Medication {
  name: string;
  dosage?: string;
  frequency?: string;
  duration?: string;
  quantity?: number;
  instructions?: string;
}

export interface Request {
  id: string;
  patient_id: string;
  patient_name: string;
  request_type: RequestType;
  status: RequestStatus;
  price?: number;
  notes?: string;
  rejection_reason?: string;
  
  // Professional assignment
  doctor_id?: string;
  doctor_name?: string;
  nurse_id?: string;
  nurse_name?: string;
  approved_by?: 'nurse' | 'doctor';
  
  // Prescription specific
  prescription_type?: PrescriptionType;
  medications?: Medication[];
  prescription_images?: string[];
  
  // Exam specific
  exam_type?: string;
  exams?: string[];
  exam_images?: string[];
  exam_description?: string;
  
  // Consultation specific
  specialty?: string;
  duration?: number;
  scheduled_at?: string;
  
  // Video room
  video_room?: VideoRoom;
  consultation_started_at?: string;
  consultation_ended_at?: string;
  consultation_duration_minutes?: number;
  consultation_notes?: string;
  
  // Signed document
  signed_document_url?: string;
  signature_data?: SignatureData;
  
  // Timestamps
  created_at?: string;
  updated_at?: string;
  assigned_at?: string;
  approved_at?: string;
  paid_at?: string;
  signed_at?: string;
}

export interface SignatureData {
  signed_by: string;
  crm?: string;
  crm_state?: string;
  signed_at: string;
}

export interface VideoRoom {
  room_id: string;
  room_name: string;
  room_url: string;
  provider: 'jitsi' | 'daily' | 'agora';
  created_at: string;
}

// ============== PAYMENT ==============

export type PaymentMethod = 'pix' | 'credit_card' | 'debit_card';

export type PaymentStatus = 'pending' | 'processing' | 'completed' | 'approved' | 'failed' | 'cancelled';

export interface Payment {
  id: string;
  request_id: string;
  patient_id: string;
  amount: number;
  method: PaymentMethod;
  status: PaymentStatus;
  pix_code?: string;
  qr_code_base64?: string;
  external_id?: string;
  ticket_url?: string;
  is_real_payment?: boolean;
  created_at?: string;
  paid_at?: string;
}

// ============== CHAT ==============

export type SenderType = 'patient' | 'doctor' | 'nurse' | 'support' | 'system';

export interface ChatMessage {
  id: string;
  request_id: string;
  sender_id: string;
  sender_name: string;
  sender_type: SenderType;
  message: string;
  attachment?: Attachment;
  read?: boolean;
  created_at?: string;
}

export interface Attachment {
  type: 'image' | 'document' | 'audio';
  url: string;
  name?: string;
  size?: number;
}

// ============== NOTIFICATION ==============

export type NotificationType = 'success' | 'warning' | 'info' | 'error' | 'push';

export interface Notification {
  id: string;
  user_id: string;
  title: string;
  message: string;
  notification_type?: NotificationType;
  read?: boolean;
  data?: Record<string, any>;
  created_at?: string;
}

// ============== REVIEW ==============

export interface Review {
  id: string;
  request_id: string;
  patient_id: string;
  doctor_id: string;
  rating: number;
  tags?: string[];
  comment?: string;
  created_at?: string;
}

// ============== API RESPONSES ==============

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface DoctorQueueResponse {
  pending: Request[];
  analyzing: Request[];
  forwarded_from_nursing: Request[];
  awaiting_payment: Request[];
  awaiting_signature: Request[];
  completed?: Request[];
}

export interface NursingQueueResponse {
  pending: Request[];
  analyzing: Request[];
  awaiting_payment: Request[];
  completed?: Request[];
}

export interface AdminStatsResponse {
  total_users: number;
  total_patients: number;
  total_doctors: number;
  total_nurses: number;
  total_requests: number;
  requests_by_status: Record<string, number>;
  requests_by_type: Record<string, number>;
  revenue_total: number;
  revenue_today: number;
}

// ============== API ERROR ==============

export interface ApiError {
  detail: string;
  status_code?: number;
}
