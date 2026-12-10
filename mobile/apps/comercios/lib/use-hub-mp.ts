import * as Linking from 'expo-linking';
import { useEffect, useRef, useState } from 'react';
import { AppState, Platform } from 'react-native';
import { hubMPApi } from './hub-mp-api';
import { createHubMPFlow, type HubMPState } from './hub-mp-flow';

const openBrowser = (url: string) => Linking.openURL(url);
const initial: HubMPState = { phase: 'idle', connection: null, uncertain: false, message: null };

export function useHubMP(api = hubMPApi, open: (url: string) => Promise<unknown> = openBrowser) {
  const [state, setState] = useState<HubMPState>(initial);
  const current = useRef<ReturnType<typeof createHubMPFlow> | null>(null);
  useEffect(() => {
    const flow = createHubMPFlow({ api, openBrowser: open });
    current.current = flow;
    const unsubscribe = flow.subscribe(setState);
    let previous = AppState.currentState;
    const subscription = AppState.addEventListener('change', next => {
      if (next === 'active' && previous !== 'active') void flow.resume();
      previous = next;
    });
    const focus = () => { void flow.resume(); };
    if (Platform.OS === 'web') window.addEventListener('focus', focus);
    void flow.load();
    return () => {
      unsubscribe(); subscription.remove();
      if (Platform.OS === 'web') window.removeEventListener('focus', focus);
      flow.dispose(); if (current.current === flow) current.current = null;
    };
  }, [api, open]);
  return { state, connect: () => current.current?.connect(), refresh: () => current.current?.refresh(),
    resume: () => current.current?.resume(), disconnect: () => current.current?.disconnect(true) };
}
