import React, { useEffect } from 'react';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { Platform } from 'react-native';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import Toast from 'react-native-toast-message';
import { AuthProvider } from '../src/contexts/AuthContext';
import { ThemeProvider } from '../src/contexts/ThemeContext';
import { toastConfig } from '../src/components/Toast';
import { ErrorBoundary } from '../src/components/ErrorBoundary';
import { COLORS } from '../src/utils/constants';
import '../src/utils/ignoreWarnings';

export default function RootLayout() {
  useEffect(() => {
    if (Platform.OS === 'web' && typeof document !== 'undefined') {
      const style = document.createElement('style');
      style.textContent = `
        [role="button"], button, a, [tabindex="0"], label[for],
        [role="switch"], [role="checkbox"] { cursor: pointer !important; }
      `;
      document.head.appendChild(style);
      return () => document.head.removeChild(style);
    }
  }, []);
  return (
    <ErrorBoundary>
      <GestureHandlerRootView style={{ flex: 1 }}>
        <ThemeProvider>
          <AuthProvider>
          <StatusBar style="dark" />
          <Stack
            screenOptions={{
              headerShown: false,
              contentStyle: { backgroundColor: COLORS.background },
              animation: 'slide_from_right',
            }}
          />
          <Toast config={toastConfig} position="top" topOffset={60} />
          </AuthProvider>
        </ThemeProvider>
      </GestureHandlerRootView>
    </ErrorBoundary>
  );
}
