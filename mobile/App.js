import React, { useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Button,
  Image,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import * as ImagePicker from 'expo-image-picker';
import * as FileSystem from 'expo-file-system';
import { Audio } from 'expo-av';

const MAX_PHOTOS = 10;

export default function App() {
  const [host, setHost] = useState('http://localhost:8000');
  const [description, setDescription] = useState('');
  const [title, setTitle] = useState('');
  const [style, setStyle] = useState('');
  const [duration, setDuration] = useState('60');
  const [photos, setPhotos] = useState([]); // { uri, name, type }

  const [isGenerating, setIsGenerating] = useState(false);
  const [step, setStep] = useState('idle'); // idle | prompt | composing | ready | error
  const [prompt, setPrompt] = useState('');

  const [audioUri, setAudioUri] = useState(null);
  const soundRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);

  useEffect(() => {
    // Allow audio in iOS silent mode
    Audio.setAudioModeAsync({ playsInSilentModeIOS: true }).catch(() => {});
    return () => {
      if (soundRef.current) {
        soundRef.current.unloadAsync();
        soundRef.current = null;
      }
    };
  }, []);

  const pickImages = async () => {
    const remaining = MAX_PHOTOS - photos.length;
    if (remaining <= 0) {
      Alert.alert('Limit reached', `You can select up to ${MAX_PHOTOS} photos.`);
      return;
    }
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('Permission required', 'We need media library permission to select photos.');
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsMultipleSelection: true,
      selectionLimit: remaining,
      quality: 0.9,
    });
    if (result.canceled) return;
    const assets = result.assets || [];
    const newItems = assets.map((a, i) => ({
      uri: a.uri,
      // Prefer mimeType; fallback to a sensible default
      type: a.mimeType || a.type || 'image/jpeg',
      name: a.fileName || a.name || `photo_${photos.length + i}.jpg`,
    }));
    setPhotos((prev) => [...prev, ...newItems].slice(0, MAX_PHOTOS));
  };

  const removePhoto = (idx) => {
    setPhotos((prev) => prev.filter((_, i) => i !== idx));
  };

  const playPause = async () => {
    if (!audioUri) return;
    if (!soundRef.current) {
      const { sound } = await Audio.Sound.createAsync({ uri: audioUri });
      soundRef.current = sound;
      sound.setOnPlaybackStatusUpdate((st) => {
        if (!st.isLoaded) return;
        setIsPlaying(st.isPlaying);
      });
      await soundRef.current.playAsync();
      return;
    }
    const status = await soundRef.current.getStatusAsync();
    if (status.isLoaded && status.isPlaying) {
      await soundRef.current.pauseAsync();
    } else if (status.isLoaded) {
      await soundRef.current.playAsync();
    }
  };

  const doGenerate = async () => {
    if (!description.trim()) {
      Alert.alert('Missing description', 'Please enter a short description.');
      return;
    }
    if (!host.startsWith('http')) {
      Alert.alert('Invalid host', 'Please provide a valid backend URL (e.g., http://192.168.1.10:8000).');
      return;
    }
    setIsGenerating(true);
    setStep('prompt');
    setPrompt('');
    setAudioUri(null);

    try {
      // Single-call approach: use /generate-song and show staged messages in UI
      const form = new FormData();
      form.append('description', description);
      if (title) form.append('title', title);
      if (style) form.append('preferred_style', style);
      if (duration) form.append('duration_seconds', String(parseInt(duration, 10) || 60));
      form.append('return_audio_base64', 'true');
      photos.forEach((p) => {
        form.append('photos', {
          uri: p.uri,
          name: p.name,
          type: p.type || 'image/jpeg',
        });
      });

      // Display staged text while the request is running
      setStep('prompt'); // Generating prompt (UI only)
      const res = await fetch(`${host.replace(/\/$/, '')}/generate-song`, {
        method: 'POST',
        body: form,
      });
      if (!res.ok) {
        const t = await res.text();
        throw new Error(`Backend error ${res.status}: ${t}`);
      }
      setStep('composing'); // Composing song (UI only)
      const json = await res.json();
      const p = json.prompt || '';
      const b64 = json.audio_b64 || '';
      setPrompt(p);
      if (!b64) {
        throw new Error('No audio_b64 found in response.');
      }
      const file = `${FileSystem.cacheDirectory}song_${Date.now()}.mp3`;
      await FileSystem.writeAsStringAsync(file, b64, {
        encoding: FileSystem.EncodingType.Base64,
      });
      setAudioUri(file);
      setStep('ready');
    } catch (e) {
      console.error(e);
      setStep('error');
      Alert.alert('Error', e.message || 'Failed to generate song');
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <View style={styles.container}>
      <StatusBar style="auto" />
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.title}>SongJournal</Text>

        <Text style={styles.label}>Backend URL</Text>
        <TextInput
          style={styles.input}
          placeholder="http://localhost:8000"
          value={host}
          onChangeText={setHost}
          autoCapitalize="none"
          autoCorrect={false}
        />

        <Text style={styles.label}>Description</Text>
        <TextInput
          style={[styles.input, styles.multiline]}
          placeholder="My day..."
          value={description}
          onChangeText={setDescription}
          multiline
        />

        <Text style={styles.label}>Title (optional)</Text>
        <TextInput style={styles.input} value={title} onChangeText={setTitle} />

        <Text style={styles.label}>Preferred Style (optional)</Text>
        <TextInput style={styles.input} value={style} onChangeText={setStyle} />

        <Text style={styles.label}>Duration seconds (&lt;= 300)</Text>
        <TextInput
          style={styles.input}
          keyboardType="number-pad"
          value={duration}
          onChangeText={setDuration}
        />

        <View style={styles.photosHeader}>
          <Text style={styles.label}>Photos ({photos.length}/{MAX_PHOTOS})</Text>
          <Button title="Add Photos" onPress={pickImages} />
        </View>
        <View style={styles.photoGrid}>
          {photos.map((p, idx) => (
            <View key={idx} style={styles.photoItem}>
              <Image source={{ uri: p.uri }} style={styles.photo} />
              <TouchableOpacity style={styles.remove} onPress={() => removePhoto(idx)}>
                <Text style={styles.removeText}>×</Text>
              </TouchableOpacity>
            </View>
          ))}
        </View>

        <View style={styles.actions}>
          <Button title={isGenerating ? 'Working…' : 'Generate Song'} onPress={doGenerate} disabled={isGenerating} />
        </View>

        <View style={styles.statusBox}>
          <Text style={styles.statusTitle}>Status</Text>
          <Text style={[styles.statusLine, step === 'prompt' && styles.active]}>• Generating prompt…</Text>
          <Text style={[styles.statusLine, step === 'composing' && styles.active]}>• ElevenLabs is generating a song…</Text>
          <Text style={[styles.statusLine, step === 'ready' && styles.active]}>• Done — ready to play</Text>
          {isGenerating && <ActivityIndicator style={{ marginTop: 8 }} />}
        </View>

        {prompt ? (
          <View style={styles.promptBox}>
            <Text style={styles.promptTitle}>Prompt used for ElevenLabs</Text>
            <Text style={styles.promptText}>{prompt}</Text>
          </View>
        ) : null}

        {audioUri ? (
          <View style={styles.player}>
            <Text style={styles.playerTitle}>Preview</Text>
            <Button title={isPlaying ? 'Pause' : 'Play'} onPress={playPause} />
          </View>
        ) : null}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#fff' },
  scroll: { padding: 16, paddingBottom: 48 },
  title: { fontSize: 24, fontWeight: '600', marginBottom: 12 },
  label: { fontSize: 14, color: '#333', marginTop: 12, marginBottom: 6 },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: Platform.OS === 'ios' ? 12 : 8,
    fontSize: 16,
  },
  multiline: { height: 90, textAlignVertical: 'top' },
  photosHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  photoGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  photoItem: { width: '30%', aspectRatio: 1, marginBottom: 8, position: 'relative' },
  photo: { width: '100%', height: '100%', borderRadius: 8 },
  remove: { position: 'absolute', top: -8, right: -8, backgroundColor: '#0008', borderRadius: 12, paddingHorizontal: 6, paddingVertical: 0 },
  removeText: { color: '#fff', fontSize: 18 },
  actions: { marginTop: 16 },
  statusBox: { marginTop: 16, padding: 12, borderWidth: 1, borderColor: '#eee', borderRadius: 8 },
  statusTitle: { fontWeight: '600', marginBottom: 6 },
  statusLine: { color: '#666', marginVertical: 2 },
  active: { color: '#000' },
  promptBox: { marginTop: 16, padding: 12, backgroundColor: '#fafafa', borderRadius: 8, borderWidth: 1, borderColor: '#eee' },
  promptTitle: { fontWeight: '600', marginBottom: 8 },
  promptText: { color: '#222' },
  player: { marginTop: 16, gap: 8 },
  playerTitle: { fontWeight: '600' },
});
