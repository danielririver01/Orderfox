import { useContext, useEffect, useRef, useState } from 'react';
import type { ComponentRef } from 'react';
import { Platform, View, useWindowDimensions } from 'react-native';
import { ProductViewportContext } from '../components/product-viewport';

/** Observa el círculo; no mantiene mediciones cuando no puede haber vapor. */
export function useProductVisibility(enabled: boolean) {
  const ref = useRef<ComponentRef<typeof View>>(null);
  const [visible, setVisible] = useState(false);
  const viewport = useContext(ProductViewportContext);
  const { width, height } = useWindowDimensions();
  useEffect(() => {
    setVisible(false);
    if (!enabled || !ref.current) return;
    let mounted = true;
    if (Platform.OS === 'web') {
      if (typeof IntersectionObserver === 'undefined') return;
      const observer = new IntersectionObserver(([entry]) => {
        if (mounted) setVisible(entry.isIntersecting && entry.intersectionRect.width > 0 && entry.intersectionRect.height > 0);
      }, { threshold: 0 });
      observer.observe(ref.current as unknown as Element);
      return () => { mounted = false; observer.disconnect(); };
    }
    const productIn = (left: number, top: number, right: number, bottom: number) => {
      ref.current?.measureInWindow((x, y, w, h) => {
        if (mounted) setVisible(w > 0 && h > 0 && x < right && x + w > left && y < bottom && y + h > top);
      });
    };
    const measure = () => {
      if (viewport?.current) viewport.current.measureInWindow((x, y, w, h) => {
        if (mounted) productIn(Math.max(0, x), Math.max(0, y), Math.min(width, x + w), Math.min(height, y + h));
      });
      else productIn(0, 0, width, height);
    };
    measure();
    const timer = setInterval(measure, 200);
    return () => { mounted = false; clearInterval(timer); };
  }, [enabled, width, height, viewport]);
  return { ref, visible: enabled && visible };
}
