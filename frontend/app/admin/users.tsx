/**
 * 👥 Admin Users Management - Premium Design
 * RenoveJá+ Telemedicina
 * 
 * Gerenciamento completo de usuários com:
 * - Lista filtrada por role
 * - Busca em tempo real
 * - Ações rápidas (editar, bloquear, excluir)
 * - Criação de novos usuários
 * - Estatísticas por tipo
 */

import React, { useState, useEffect, useMemo } from 'react';
import { View,
  Text,
  StyleSheet,
  ScrollView,
  StatusBar,
  TextInput,
  RefreshControl,
  Alert,
  ActivityIndicator,
  Modal,
  Dimensions } from 'react-native';
import { Touchable } from '@/components/Touchable';
import { LinearGradient } from 'expo-linear-gradient';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api } from '@/services/api';
import { useColors } from '@/contexts/ThemeContext';

const { width } = Dimensions.get('window');

interface User {
  id: string;
  name: string;
  email: string;
  role: 'patient' | 'doctor' | 'nurse' | 'admin';
  crm?: string;
  coren?: string;
  specialty?: string;
  phone?: string;
  created_at: string;
  is_active: boolean;
  total_requests?: number;
}

type RoleFilter = 'all' | 'patient' | 'doctor' | 'nurse' | 'admin';

const getRoleConfig = (colors: ReturnType<typeof useColors>) => ({
  all: { label: 'Todos', icon: 'people', color: colors.primary },
  patient: { label: 'Pacientes', icon: 'person', color: colors.primary },
  doctor: { label: 'Médicos', icon: 'medkit', color: colors.success },
  nurse: { label: 'Enfermeiros', icon: 'medical', color: '#8B5CF6' },
  admin: { label: 'Admins', icon: 'shield', color: colors.warning },
});

export default function AdminUsersScreen() {
  const colors = useColors();
  const styles = createStyles(colors);
  const roleConfig = getRoleConfig(colors);
  const router = useRouter();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRole, setSelectedRole] = useState<RoleFilter>('all');
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [showUserModal, setShowUserModal] = useState(false);

  useEffect(() => {
    loadUsers();
  }, []);

  const loadUsers = async () => {
    try {
      const data = await api.getAdminUsers();
      setUsers(Array.isArray(data) ? data : data.users || []);
    } catch (error) {
      console.error('Error loading users:', error);
      Alert.alert('Erro', 'Não foi possível carregar os usuários. Tente novamente.');
      setUsers([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const filteredUsers = useMemo(() => {
    return users.filter(user => {
      const matchesRole = selectedRole === 'all' || user.role === selectedRole;
      const matchesSearch = searchQuery === '' || 
        user.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        user.email.toLowerCase().includes(searchQuery.toLowerCase());
      return matchesRole && matchesSearch;
    });
  }, [users, selectedRole, searchQuery]);

  const userCounts = useMemo(() => {
    return {
      all: users.length,
      patient: users.filter(u => u.role === 'patient').length,
      doctor: users.filter(u => u.role === 'doctor').length,
      nurse: users.filter(u => u.role === 'nurse').length,
      admin: users.filter(u => u.role === 'admin').length,
    };
  }, [users]);

  const handleUserAction = (action: string, user: User) => {
    switch (action) {
      case 'view':
        setSelectedUser(user);
        setShowUserModal(true);
        break;
      case 'edit':
        Alert.alert('Editar', `Editar usuário ${user.name}`);
        break;
      case 'block':
        Alert.alert(
          user.is_active ? 'Bloquear Usuário' : 'Desbloquear Usuário',
          `Tem certeza que deseja ${user.is_active ? 'bloquear' : 'desbloquear'} ${user.name}?`,
          [
            { text: 'Cancelar', style: 'cancel' },
            { 
              text: 'Confirmar', 
              style: 'destructive',
              onPress: () => toggleUserStatus(user),
            },
          ]
        );
        break;
      case 'delete':
        Alert.alert(
          'Excluir Usuário',
          `Tem certeza que deseja excluir ${user.name}? Esta ação não pode ser desfeita.`,
          [
            { text: 'Cancelar', style: 'cancel' },
            { 
              text: 'Excluir', 
              style: 'destructive',
              onPress: () => deleteUser(user),
            },
          ]
        );
        break;
    }
  };

  const toggleUserStatus = async (user: User) => {
    try {
      await api.updateUserStatus(user.id, !user.is_active);
      setUsers(users.map(u =>
        u.id === user.id ? { ...u, is_active: !u.is_active } : u
      ));
      Alert.alert('Sucesso', `Usuário ${user.is_active ? 'bloqueado' : 'desbloqueado'} com sucesso`);
    } catch (error) {
      Alert.alert('Erro', 'Não foi possível alterar o status do usuário');
    }
  };

  const deleteUser = async (user: User) => {
    try {
      // Desativar usuário em vez de excluir (soft delete via API)
      await api.updateUserStatus(user.id, false);
      setUsers(users.map(u =>
        u.id === user.id ? { ...u, is_active: false } : u
      ));
      Alert.alert('Sucesso', 'Usuário desativado com sucesso');
    } catch (error) {
      Alert.alert('Erro', 'Não foi possível desativar o usuário');
    }
  };

  const getRoleInfo = (role: string) => {
    switch (role) {
      case 'patient': return { label: 'Paciente', color: colors.primary, icon: 'person' };
      case 'doctor': return { label: 'Médico', color: colors.success, icon: 'medkit' };
      case 'nurse': return { label: 'Enfermeiro', color: '#8B5CF6', icon: 'medical' };
      case 'admin': return { label: 'Admin', color: colors.warning, icon: 'shield' };
      default: return { label: role, color: colors.textSecondary, icon: 'person' };
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={colors.primary} />
        <Text style={styles.loadingText}>Carregando usuários...</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor={colors.textPrimary} />
      
      {/* Header */}
      <LinearGradient colors={colors.headerGradient} style={styles.header}>
        <View style={styles.headerTop}>
          <Touchable style={styles.backButton} onPress={() => router.back()}>
            <Ionicons name="arrow-back" size={24} color="#FFFFFF" />
          </Touchable>
          <View style={styles.headerTitleContainer}>
            <Text style={styles.headerTitle}>👥 Usuários</Text>
            <Text style={styles.headerSubtitle}>{users.length} usuários cadastrados</Text>
          </View>
          <Touchable 
            style={styles.addButton}
            onPress={() => Alert.alert('Novo Usuário', 'Função em desenvolvimento')}
          >
            <Ionicons name="add" size={24} color="#FFFFFF" />
          </Touchable>
        </View>

        {/* Search Bar */}
        <View style={styles.searchContainer}>
          <Ionicons name="search" size={20} color="rgba(255,255,255,0.5)" />
          <TextInput
            style={styles.searchInput}
            placeholder="Buscar por nome ou email..."
            placeholderTextColor="rgba(255,255,255,0.5)"
            value={searchQuery}
            onChangeText={setSearchQuery}
          />
          {searchQuery !== '' && (
            <Touchable onPress={() => setSearchQuery('')}>
              <Ionicons name="close-circle" size={20} color="rgba(255,255,255,0.5)" />
            </Touchable>
          )}
        </View>
      </LinearGradient>

      {/* Role Filter Tabs */}
      <ScrollView 
        horizontal 
        showsHorizontalScrollIndicator={false}
        style={styles.filterContainer}
        contentContainerStyle={styles.filterContent}
      >
        {(Object.keys(roleConfig) as RoleFilter[]).map((role) => {
          const config = roleConfig[role];
          const isSelected = selectedRole === role;
          return (
            <Touchable
              key={role}
              style={[styles.filterTab, isSelected && styles.filterTabActive]}
              onPress={() => setSelectedRole(role)}
            >
              <Ionicons 
                name={config.icon as any} 
                size={18} 
                color={isSelected ? '#FFFFFF' : config.color} 
              />
              <Text style={[styles.filterTabText, isSelected && styles.filterTabTextActive]}>
                {config.label}
              </Text>
              <View style={[styles.filterBadge, isSelected && styles.filterBadgeActive]}>
                <Text style={[styles.filterBadgeText, isSelected && styles.filterBadgeTextActive]}>
                  {userCounts[role]}
                </Text>
              </View>
            </Touchable>
          );
        })}
      </ScrollView>

      {/* User List */}
      <ScrollView
        style={styles.content}
        keyboardShouldPersistTaps="always"
        contentContainerStyle={styles.contentContainer}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => { setRefreshing(true); loadUsers(); }}
            tintColor={colors.primary}
          />
        }
      >
        {filteredUsers.length === 0 ? (
          <View style={styles.emptyState}>
            <Ionicons name="people-outline" size={48} color="#CDD5DA" />
            <Text style={styles.emptyStateText}>Nenhum usuário encontrado</Text>
            <Text style={styles.emptyStateSubtext}>Tente ajustar os filtros</Text>
          </View>
        ) : (
          filteredUsers.map((user) => {
            const roleInfo = getRoleInfo(user.role);
            return (
              <Touchable
                key={user.id}
                style={styles.userCard}
                onPress={() => handleUserAction('view', user)}
                activeOpacity={0.7}
              >
                <View style={[styles.userAvatar, { backgroundColor: roleInfo.color + '15' }]}>
                  <Ionicons name={roleInfo.icon as any} size={24} color={roleInfo.color} />
                </View>
                <View style={styles.userInfo}>
                  <View style={styles.userNameRow}>
                    <Text style={styles.userName}>{user.name}</Text>
                    {!user.is_active && (
                      <View style={styles.blockedBadge}>
                        <Text style={styles.blockedBadgeText}>Bloqueado</Text>
                      </View>
                    )}
                  </View>
                  <Text style={styles.userEmail}>{user.email}</Text>
                  <View style={styles.userMeta}>
                    <View style={[styles.roleBadge, { backgroundColor: roleInfo.color + '15' }]}>
                      <Text style={[styles.roleBadgeText, { color: roleInfo.color }]}>
                        {roleInfo.label}
                      </Text>
                    </View>
                    {user.crm && <Text style={styles.userCrm}>{user.crm}</Text>}
                    {user.coren && <Text style={styles.userCrm}>{user.coren}</Text>}
                  </View>
                </View>
                <Touchable 
                  style={styles.moreButton}
                  onPress={() => {
                    Alert.alert(
                      user.name,
                      'Escolha uma ação',
                      [
                        { text: 'Ver detalhes', onPress: () => handleUserAction('view', user) },
                        { text: 'Editar', onPress: () => handleUserAction('edit', user) },
                        { 
                          text: user.is_active ? 'Bloquear' : 'Desbloquear', 
                          onPress: () => handleUserAction('block', user),
                          style: 'destructive',
                        },
                        { text: 'Cancelar', style: 'cancel' },
                      ]
                    );
                  }}
                >
                  <Ionicons name="ellipsis-vertical" size={20} color="#9BA7AF" />
                </Touchable>
              </Touchable>
            );
          })
        )}

        <View style={{ height: 40 }} />
      </ScrollView>

      {/* User Detail Modal */}
      <Modal
        visible={showUserModal}
        animationType="slide"
        transparent={true}
        onRequestClose={() => setShowUserModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Detalhes do Usuário</Text>
              <Touchable onPress={() => setShowUserModal(false)}>
                <Ionicons name="close" size={24} color={colors.textPrimary} />
              </Touchable>
            </View>

            {selectedUser && (
              <ScrollView style={styles.modalBody}>
                {/* Avatar */}
                <View style={styles.modalAvatar}>
                  <View style={[styles.avatarLarge, { backgroundColor: getRoleInfo(selectedUser.role).color + '15' }]}>
                    <Ionicons 
                      name={getRoleInfo(selectedUser.role).icon as any} 
                      size={40} 
                      color={getRoleInfo(selectedUser.role).color} 
                    />
                  </View>
                  <Text style={styles.modalUserName}>{selectedUser.name}</Text>
                  <View style={[styles.roleBadge, { backgroundColor: getRoleInfo(selectedUser.role).color + '15' }]}>
                    <Text style={[styles.roleBadgeText, { color: getRoleInfo(selectedUser.role).color }]}>
                      {getRoleInfo(selectedUser.role).label}
                    </Text>
                  </View>
                </View>

                {/* Info Fields */}
                <View style={styles.modalFields}>
                  <FieldItem icon="mail" label="Email" value={selectedUser.email} />
                  {selectedUser.phone && <FieldItem icon="call" label="Telefone" value={selectedUser.phone} />}
                  {selectedUser.crm && <FieldItem icon="medkit" label="CRM" value={selectedUser.crm} />}
                  {selectedUser.coren && <FieldItem icon="medical" label="COREN" value={selectedUser.coren} />}
                  {selectedUser.specialty && <FieldItem icon="ribbon" label="Especialidade" value={selectedUser.specialty} />}
                  <FieldItem 
                    icon="calendar" 
                    label="Cadastrado em" 
                    value={new Date(selectedUser.created_at).toLocaleDateString('pt-BR')} 
                  />
                  <FieldItem 
                    icon="shield-checkmark" 
                    label="Status" 
                    value={selectedUser.is_active ? 'Ativo' : 'Bloqueado'} 
                    valueColor={selectedUser.is_active ? '#10B981' : '#EF4444'}
                  />
                </View>

                {/* Actions */}
                <View style={styles.modalActions}>
                  <Touchable 
                    style={[styles.modalActionBtn, styles.editBtn]}
                    onPress={() => { setShowUserModal(false); handleUserAction('edit', selectedUser); }}
                  >
                    <Ionicons name="create" size={18} color={colors.primary} />
                    <Text style={styles.editBtnText}>Editar</Text>
                  </Touchable>
                  <Touchable 
                    style={[styles.modalActionBtn, styles.blockBtn]}
                    onPress={() => { setShowUserModal(false); handleUserAction('block', selectedUser); }}
                  >
                    <Ionicons name={selectedUser.is_active ? 'lock-closed' : 'lock-open'} size={18} color="#F59E0B" />
                    <Text style={styles.blockBtnText}>{selectedUser.is_active ? 'Bloquear' : 'Desbloquear'}</Text>
                  </Touchable>
                </View>
              </ScrollView>
            )}
          </View>
        </View>
      </Modal>
    </View>
  );
}

function FieldItem({ icon, label, value, valueColor }: any) {
  return (
    <View style={styles.fieldItem}>
      <View style={styles.fieldIcon}>
        <Ionicons name={icon} size={18} color="#6B7C85" />
      </View>
      <View style={styles.fieldContent}>
        <Text style={styles.fieldLabel}>{label}</Text>
        <Text style={[styles.fieldValue, valueColor && { color: valueColor }]}>{value}</Text>
      </View>
    </View>
  );
}

function createStyles(colors: ReturnType<typeof useColors>) {
  return StyleSheet.create({
    container: { flex: 1, backgroundColor: colors.background },
  loadingContainer: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  loadingText: { marginTop: 12, fontSize: 14, color: colors.textSecondary },

  // Header
  header: { paddingTop: 50, paddingBottom: 16, paddingHorizontal: 20 },
  headerTop: { flexDirection: 'row', alignItems: 'center', marginBottom: 16 },
  backButton: { width: 40, height: 40, borderRadius: 12, backgroundColor: 'rgba(255,255,255,0.15)', alignItems: 'center', justifyContent: 'center' },
  headerTitleContainer: { flex: 1, marginLeft: 16 },
  headerTitle: { fontSize: 22, fontWeight: '700', color: colors.card },
  headerSubtitle: { fontSize: 13, color: 'rgba(255,255,255,0.7)', marginTop: 2 },
  addButton: { width: 40, height: 40, borderRadius: 12, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center' },

  searchContainer: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: 12, paddingHorizontal: 14, paddingVertical: 10, gap: 10 },
  searchInput: { flex: 1, fontSize: 15, color: colors.card },

  // Filter Tabs
  filterContainer: { backgroundColor: colors.card, borderBottomWidth: 1, borderBottomColor: '#E4E9EC' },
  filterContent: { paddingHorizontal: 16, paddingVertical: 12, gap: 8 },
  filterTab: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 8, paddingHorizontal: 14, borderRadius: 20, backgroundColor: colors.background },
  filterTabActive: { backgroundColor: colors.primary },
  filterTabText: { fontSize: 13, fontWeight: '500', color: colors.textPrimary },
  filterTabTextActive: { color: colors.card },
  filterBadge: { backgroundColor: colors.border, paddingHorizontal: 6, paddingVertical: 2, borderRadius: 10 },
  filterBadgeActive: { backgroundColor: 'rgba(255,255,255,0.3)' },
  filterBadgeText: { fontSize: 11, fontWeight: '600', color: colors.textSecondary },
  filterBadgeTextActive: { color: colors.card },

  // Content
  content: { flex: 1 },
  contentContainer: { padding: 20 },

  // Empty State
  emptyState: { alignItems: 'center', paddingVertical: 60 },
  emptyStateText: { fontSize: 16, fontWeight: '500', color: colors.textSecondary, marginTop: 16 },
  emptyStateSubtext: { fontSize: 13, color: colors.textMuted, marginTop: 4 },

  // User Card
  userCard: { flexDirection: 'row', alignItems: 'center', backgroundColor: colors.card, borderRadius: 16, padding: 14, marginBottom: 10, shadowColor: colors.textPrimary, shadowOffset: { width: 0, height: 2 }, shadowOpacity: 0.04, shadowRadius: 8, elevation: 2 },
  userAvatar: { width: 50, height: 50, borderRadius: 14, alignItems: 'center', justifyContent: 'center', marginRight: 12 },
  userInfo: { flex: 1 },
  userNameRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  userName: { fontSize: 15, fontWeight: '600', color: colors.textPrimary },
  blockedBadge: { backgroundColor: '#FEE2E2', paddingHorizontal: 6, paddingVertical: 2, borderRadius: 6 },
  blockedBadgeText: { fontSize: 10, fontWeight: '600', color: colors.error },
  userEmail: { fontSize: 13, color: colors.textSecondary, marginTop: 2 },
  userMeta: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 6 },
  roleBadge: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 6 },
  roleBadgeText: { fontSize: 11, fontWeight: '600' },
  userCrm: { fontSize: 11, color: colors.textMuted },
  moreButton: { width: 36, height: 36, alignItems: 'center', justifyContent: 'center' },

  // Modal
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'flex-end' },
  modalContent: { backgroundColor: colors.card, borderTopLeftRadius: 24, borderTopRightRadius: 24, maxHeight: '80%' },
  modalHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: 20, borderBottomWidth: 1, borderBottomColor: '#E4E9EC' },
  modalTitle: { fontSize: 18, fontWeight: '600', color: colors.textPrimary },
  modalBody: { padding: 20 },
  modalAvatar: { alignItems: 'center', marginBottom: 24 },
  avatarLarge: { width: 80, height: 80, borderRadius: 24, alignItems: 'center', justifyContent: 'center', marginBottom: 12 },
  modalUserName: { fontSize: 20, fontWeight: '600', color: colors.textPrimary, marginBottom: 8 },
  modalFields: { gap: 12, marginBottom: 24 },
  fieldItem: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: colors.background, padding: 14, borderRadius: 12 },
  fieldIcon: { width: 36, height: 36, borderRadius: 10, backgroundColor: colors.card, alignItems: 'center', justifyContent: 'center' },
  fieldContent: { flex: 1 },
  fieldLabel: { fontSize: 11, color: colors.textMuted },
  fieldValue: { fontSize: 14, fontWeight: '500', color: colors.textPrimary, marginTop: 2 },
  modalActions: { flexDirection: 'row', gap: 10 },
  modalActionBtn: { flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, paddingVertical: 14, borderRadius: 12 },
  editBtn: { backgroundColor: colors.primaryLight },
  editBtnText: { fontSize: 14, fontWeight: '600', color: colors.primary },
  blockBtn: { backgroundColor: '#FEF3C7' },
  blockBtnText: { fontSize: 14, fontWeight: '600', color: colors.warning },
  });
}
