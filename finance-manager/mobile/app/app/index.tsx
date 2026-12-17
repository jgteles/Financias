import { StatusBar } from 'expo-status-bar'
import { Text, View } from 'react-native'

export default function StartScreen() {
  return (
    <View style={{ flex: 1, backgroundColor: '#173f35', justifyContent: 'center', alignItems: 'center', padding: 24 }}>
      <Text style={{ color: '#fff', fontSize: 24, fontWeight: '700' }}>Finance Manager</Text>
      <Text style={{ color: '#bfe1d6', marginTop: 10, textAlign: 'center' }}>Estrutura mobile preparada para as próximas fases.</Text>
      <StatusBar style="light" />
    </View>
  )
}
