import { createContext, useRef } from 'react';
import type { ComponentRef, RefObject } from 'react';
import { ScrollView } from 'react-native';
import type { ScrollViewProps } from 'react-native';

export const ProductViewportContext = createContext<RefObject<ComponentRef<typeof ScrollView> | null> | null>(null);

/** Solo expone la geometría del scroll; conserva sus propiedades y composición. */
export function ProductViewport(props: ScrollViewProps) {
  const ref = useRef<ComponentRef<typeof ScrollView>>(null);
  return <ProductViewportContext.Provider value={ref}>
    <ScrollView ref={ref} {...props} />
  </ProductViewportContext.Provider>;
}
