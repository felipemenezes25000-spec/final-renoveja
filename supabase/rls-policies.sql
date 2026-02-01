-- ============================================
-- RenoveJá+ - Row Level Security Policies
-- Políticas granulares por role/ownership
-- ============================================
-- 
-- IMPORTANTE: Execute este arquivo APÓS o schema.sql
-- Substitui as policies genéricas "Service role full access"
--
-- Roles: patient, doctor, nurse, admin
-- ============================================

-- ============================================
-- REMOVER POLICIES GENÉRICAS EXISTENTES
-- ============================================
DROP POLICY IF EXISTS "Service role full access" ON users;
DROP POLICY IF EXISTS "Service role full access" ON doctor_profiles;
DROP POLICY IF EXISTS "Service role full access" ON nurse_profiles;
DROP POLICY IF EXISTS "Service role full access" ON requests;
DROP POLICY IF EXISTS "Service role full access" ON payments;
DROP POLICY IF EXISTS "Service role full access" ON chat_messages;
DROP POLICY IF EXISTS "Service role full access" ON notifications;
DROP POLICY IF EXISTS "Service role full access" ON active_tokens;

-- ============================================
-- USERS TABLE POLICIES
-- ============================================

-- Usuário pode ver apenas seu próprio registro
CREATE POLICY "users_select_own" ON users
    FOR SELECT
    USING (
        auth.uid()::text = id::text
        OR auth.jwt()->>'role' = 'service_role'
    );

-- Usuário pode atualizar apenas seu próprio registro
CREATE POLICY "users_update_own" ON users
    FOR UPDATE
    USING (
        auth.uid()::text = id::text
        OR auth.jwt()->>'role' = 'service_role'
    );

-- Apenas service_role pode inserir (registro via backend)
CREATE POLICY "users_insert_service" ON users
    FOR INSERT
    WITH CHECK (auth.jwt()->>'role' = 'service_role');

-- Apenas service_role pode deletar
CREATE POLICY "users_delete_service" ON users
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- DOCTOR_PROFILES TABLE POLICIES
-- ============================================

-- Qualquer usuário autenticado pode ver perfis de médicos (para escolher médico)
CREATE POLICY "doctor_profiles_select_all" ON doctor_profiles
    FOR SELECT
    USING (auth.role() = 'authenticated' OR auth.jwt()->>'role' = 'service_role');

-- Médico pode atualizar apenas seu próprio perfil
CREATE POLICY "doctor_profiles_update_own" ON doctor_profiles
    FOR UPDATE
    USING (
        auth.uid()::text = user_id::text
        OR auth.jwt()->>'role' = 'service_role'
    );

-- Apenas service_role pode inserir/deletar
CREATE POLICY "doctor_profiles_insert_service" ON doctor_profiles
    FOR INSERT
    WITH CHECK (auth.jwt()->>'role' = 'service_role');

CREATE POLICY "doctor_profiles_delete_service" ON doctor_profiles
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- NURSE_PROFILES TABLE POLICIES
-- ============================================

-- Qualquer usuário autenticado pode ver perfis de enfermeiros
CREATE POLICY "nurse_profiles_select_all" ON nurse_profiles
    FOR SELECT
    USING (auth.role() = 'authenticated' OR auth.jwt()->>'role' = 'service_role');

-- Enfermeiro pode atualizar apenas seu próprio perfil
CREATE POLICY "nurse_profiles_update_own" ON nurse_profiles
    FOR UPDATE
    USING (
        auth.uid()::text = user_id::text
        OR auth.jwt()->>'role' = 'service_role'
    );

-- Apenas service_role pode inserir/deletar
CREATE POLICY "nurse_profiles_insert_service" ON nurse_profiles
    FOR INSERT
    WITH CHECK (auth.jwt()->>'role' = 'service_role');

CREATE POLICY "nurse_profiles_delete_service" ON nurse_profiles
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- REQUESTS TABLE POLICIES
-- ============================================

-- Paciente vê apenas suas próprias solicitações
-- Médico vê solicitações atribuídas a ele OU pendentes (status = 'submitted', 'pending')
-- Enfermeiro vê exames pendentes ou atribuídos
-- Admin vê tudo (via service_role no backend)
CREATE POLICY "requests_select" ON requests
    FOR SELECT
    USING (
        -- Service role (backend) tem acesso total
        auth.jwt()->>'role' = 'service_role'
        -- Paciente vê suas próprias solicitações
        OR patient_id::text = auth.uid()::text
        -- Médico vê solicitações atribuídas ou pendentes de prescrição/consulta
        OR (
            doctor_id::text = auth.uid()::text
            OR (
                doctor_id IS NULL 
                AND status IN ('submitted', 'pending', 'in_review')
                AND request_type IN ('prescription', 'consultation')
            )
        )
        -- Enfermeiro vê exames atribuídos ou pendentes
        OR (
            nurse_id::text = auth.uid()::text
            OR (
                nurse_id IS NULL
                AND status IN ('submitted', 'pending', 'in_nursing_review')
                AND request_type = 'exam'
            )
        )
    );

-- Paciente pode inserir (criar) solicitações
CREATE POLICY "requests_insert" ON requests
    FOR INSERT
    WITH CHECK (
        auth.jwt()->>'role' = 'service_role'
        OR patient_id::text = auth.uid()::text
    );

-- Atualizações via service_role (backend controla a lógica)
CREATE POLICY "requests_update" ON requests
    FOR UPDATE
    USING (
        auth.jwt()->>'role' = 'service_role'
        -- Médico pode atualizar solicitações atribuídas
        OR doctor_id::text = auth.uid()::text
        -- Enfermeiro pode atualizar exames atribuídos
        OR nurse_id::text = auth.uid()::text
    );

-- Apenas service_role pode deletar
CREATE POLICY "requests_delete" ON requests
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- PAYMENTS TABLE POLICIES
-- ============================================

-- Paciente vê apenas seus próprios pagamentos
CREATE POLICY "payments_select_own" ON payments
    FOR SELECT
    USING (
        auth.jwt()->>'role' = 'service_role'
        OR patient_id::text = auth.uid()::text
    );

-- Inserção via service_role (pagamento criado pelo backend)
CREATE POLICY "payments_insert_service" ON payments
    FOR INSERT
    WITH CHECK (auth.jwt()->>'role' = 'service_role');

-- Atualização via service_role (confirmação de pagamento)
CREATE POLICY "payments_update_service" ON payments
    FOR UPDATE
    USING (auth.jwt()->>'role' = 'service_role');

-- Apenas service_role pode deletar
CREATE POLICY "payments_delete_service" ON payments
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- CHAT_MESSAGES TABLE POLICIES
-- ============================================

-- Participantes da solicitação podem ver mensagens
-- (paciente, médico ou enfermeiro atribuído)
CREATE POLICY "chat_messages_select" ON chat_messages
    FOR SELECT
    USING (
        auth.jwt()->>'role' = 'service_role'
        OR EXISTS (
            SELECT 1 FROM requests r
            WHERE r.id = chat_messages.request_id
            AND (
                r.patient_id::text = auth.uid()::text
                OR r.doctor_id::text = auth.uid()::text
                OR r.nurse_id::text = auth.uid()::text
            )
        )
    );

-- Participantes podem enviar mensagens
CREATE POLICY "chat_messages_insert" ON chat_messages
    FOR INSERT
    WITH CHECK (
        auth.jwt()->>'role' = 'service_role'
        OR EXISTS (
            SELECT 1 FROM requests r
            WHERE r.id = request_id
            AND (
                r.patient_id::text = auth.uid()::text
                OR r.doctor_id::text = auth.uid()::text
                OR r.nurse_id::text = auth.uid()::text
            )
        )
    );

-- Atualização (marcar como lida) via service_role
CREATE POLICY "chat_messages_update" ON chat_messages
    FOR UPDATE
    USING (auth.jwt()->>'role' = 'service_role');

-- Apenas service_role pode deletar
CREATE POLICY "chat_messages_delete" ON chat_messages
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- NOTIFICATIONS TABLE POLICIES
-- ============================================

-- Usuário vê apenas suas próprias notificações
CREATE POLICY "notifications_select_own" ON notifications
    FOR SELECT
    USING (
        auth.jwt()->>'role' = 'service_role'
        OR user_id::text = auth.uid()::text
    );

-- Inserção via service_role (notificações criadas pelo backend)
CREATE POLICY "notifications_insert_service" ON notifications
    FOR INSERT
    WITH CHECK (auth.jwt()->>'role' = 'service_role');

-- Usuário pode atualizar (marcar como lida) suas próprias notificações
CREATE POLICY "notifications_update_own" ON notifications
    FOR UPDATE
    USING (
        auth.jwt()->>'role' = 'service_role'
        OR user_id::text = auth.uid()::text
    );

-- Apenas service_role pode deletar
CREATE POLICY "notifications_delete_service" ON notifications
    FOR DELETE
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- ACTIVE_TOKENS TABLE POLICIES
-- ============================================

-- Tokens gerenciados apenas via service_role (backend)
CREATE POLICY "active_tokens_all_service" ON active_tokens
    FOR ALL
    USING (auth.jwt()->>'role' = 'service_role');

-- ============================================
-- REVIEWS TABLE (se existir)
-- ============================================
-- Adicionar policies se a tabela reviews existir no schema

-- ============================================
-- DONE!
-- ============================================
-- 
-- Para aplicar:
-- 1. Conecte ao Supabase SQL Editor
-- 2. Execute este arquivo
-- 3. Teste com diferentes usuários
--
-- Nota: O backend usa service_role_key, então continua
-- com acesso total. Estas policies protegem contra
-- acesso direto via anon_key ou authenticated users.
-- ============================================
