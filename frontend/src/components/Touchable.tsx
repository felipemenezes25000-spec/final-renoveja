/**
 * Touchable - Compatible with web (Pressable-based)
 * Use this instead of TouchableOpacity for reliable clicks on web
 */
import React from 'react';
import { Pressable, Platform, StyleProp, ViewStyle } from 'react-native';

interface TouchableProps {
  onPress?: () => void;
  onLongPress?: () => void;
  disabled?: boolean;
  activeOpacity?: number;
  style?: StyleProp<ViewStyle>;
  children: React.ReactNode;
}

export function Touchable({
  onPress,
  onLongPress,
  disabled = false,
  activeOpacity = 0.7,
  style,
  children,
}: TouchableProps) {
  return (
    <Pressable
      onPress={onPress}
      onLongPress={onLongPress}
      disabled={disabled}
      style={({ pressed }) => [
        style as object,
        { opacity: disabled ? 0.5 : pressed ? activeOpacity : 1 },
        Platform.OS === 'web' ? { cursor: 'pointer' as const } : {},
      ]}
    >
      {children}
    </Pressable>
  );
}
