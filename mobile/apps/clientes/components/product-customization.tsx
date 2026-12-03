import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { useEffect, useRef, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { cartLineKey, lineUnitPrice, money, useCart } from '../lib/cart';
import { colors } from '../lib/colors';
import { ProductPhotoFrame } from './product-photo-frame';

/** El contrato vigente solo ofrece adicionales opcionales, sin grupos/min/max. */
export function ProductCustomization({ product, store, onClose }: {
  product: MarketplaceProduct; store: MarketplaceStore; onClose: () => void;
}) {
  const { cart, pending, add } = useCart();
  const [selected, setSelected] = useState<number[]>([]);
  const [quantity, setQuantity] = useState(1);
  const [replace, setReplace] = useState(false);
  const submitted = useRef(false);
  const modifiers = product.modifiers ?? [];
  const key = cartLineKey(product.id, selected);
  const ownCart = cart?.store.id === store.id ? cart : null;
  const matching = ownCart?.lines.find(line => line.key === key);
  const remaining = 99 - (matching?.quantity ?? 0);
  const full = !!ownCart && ownCart.lines.length >= 50 && !matching;
  const available = product.is_available && store.is_open_now && !pending;
  const validOptions = new Set(selected).size === selected.length && selected.every(id => modifiers.some(modifier => modifier.id === id));
  const valid = available && validOptions && !full && Number.isInteger(quantity) && quantity >= 1 && quantity <= remaining;
  const unitPrice = lineUnitPrice(product, selected);
  const total = unitPrice * quantity;
  useEffect(() => { setQuantity(value => Math.max(1, Math.min(value, remaining))); }, [remaining]);

  function submit(overwrite = false) {
    if (!valid || submitted.current) return;
    if (cart && cart.store.id !== store.id && !overwrite) { setReplace(true); return; }
    submitted.current = true;
    add(store, product, selected, overwrite, quantity);
    onClose();
  }

  const notice = !store.is_open_now ? 'La tienda está cerrada.' : !product.is_available ? 'Este producto está agotado.'
    : pending ? 'Espera a que termine la operación del carrito.'
    : full ? 'Tu carrito tiene el máximo de selecciones. Elimina alguna para continuar.'
    : remaining === 0 ? 'Ya tienes el máximo de unidades de esta selección en tu carrito.' : null;

  return <Modal visible animationType="none" presentationStyle="fullScreen" onRequestClose={onClose}>
    <SafeAreaView testID="product-customization" edges={['top', 'left', 'right']} style={styles.screen}>
      <View style={[styles.column, styles.header]}>
        <Text style={styles.headerTitle}>Personaliza tu producto</Text>
        <Pressable accessibilityRole="button" accessibilityLabel="Cerrar" onPress={onClose} style={styles.close}>
          <Text style={styles.closeText}>Cerrar</Text>
        </Pressable>
      </View>
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.scroll}>
        <View style={[styles.column, styles.body]}>
          <ProductPhotoFrame photo={product.image_url} name={product.name} aspectRatio={4 / 3} />
          <View style={styles.productCopy}>
            <Text accessibilityRole="header" style={styles.name}>{product.name}</Text>
            {!!product.description && <Text style={styles.description}>{product.description}</Text>}
            <Text style={styles.basePrice}>Precio base {money(product.price)}</Text>
          </View>
          <View style={styles.group}>
            <View style={styles.groupHeader}>
              <Text accessibilityRole="header" style={styles.groupTitle}>Adicionales</Text>
              <Text style={styles.optional}>Opcionales</Text>
            </View>
            {modifiers.map(modifier => {
              const checked = selected.includes(modifier.id);
              return <Pressable key={modifier.id} accessibilityRole="checkbox" accessibilityState={{ checked, disabled: !available }}
                accessibilityLabel={`${modifier.name}, ${money(modifier.price)}`} disabled={!available}
                onPress={() => { setReplace(false); setSelected(current => checked ? current.filter(id => id !== modifier.id) : [...current, modifier.id]); }}
                style={[styles.option, checked && styles.optionSelected]}>
                <View accessible={false} style={[styles.checkbox, checked && styles.checkboxSelected]}>
                  {checked && <Text style={styles.check}>✓</Text>}
                </View>
                <Text style={styles.optionName}>{modifier.name}</Text>
                <Text style={styles.optionPrice}>+{money(modifier.price)}</Text>
              </Pressable>;
            })}
          </View>
        </View>
      </ScrollView>
      <SafeAreaView testID="customization-footer" edges={['bottom']} style={styles.footer}>
        <View style={[styles.column, styles.footerContent]}>
          {notice && <Text accessibilityLiveRegion="polite" style={styles.notice}>{notice}</Text>}
          {replace && <View style={styles.replacement}>
            <Text accessibilityLiveRegion="polite" style={styles.description}>
              Tu carrito tiene productos de {cart?.store.name}. ¿Quieres vaciarlo para pedir aquí?
            </Text>
            <Pressable accessibilityRole="button" onPress={() => setReplace(false)} style={styles.keep}>
              <Text style={styles.closeText}>Conservar carrito</Text>
            </Pressable>
          </View>}
          <View style={styles.quantityRow}>
            <Text style={styles.groupTitle}>Cantidad</Text>
            <View style={styles.stepper}>
              <Pressable accessibilityRole="button" accessibilityLabel="Disminuir cantidad" disabled={!available || quantity <= 1}
                onPress={() => setQuantity(value => Math.max(1, value - 1))} style={[styles.step, quantity <= 1 && styles.disabled]}>
                <Text style={styles.stepText}>−</Text>
              </Pressable>
              <Text accessibilityLabel={`${quantity} unidades`} style={styles.quantity}>{quantity}</Text>
              <Pressable accessibilityRole="button" accessibilityLabel="Aumentar cantidad" disabled={!available || quantity >= remaining}
                onPress={() => setQuantity(value => Math.min(remaining, value + 1))} style={[styles.step, quantity >= remaining && styles.disabled]}>
                <Text style={styles.stepText}>+</Text>
              </Pressable>
            </View>
          </View>
          <Pressable accessibilityRole="button" accessibilityLabel={`${replace ? 'Vaciar y agregar' : 'Agregar al carrito'}, ${quantity} ${quantity === 1 ? 'unidad' : 'unidades'}, ${money(total)}`}
            disabled={!valid} onPress={() => submit(replace)} style={[styles.action, !valid && styles.disabled]}>
            <Text style={styles.actionText}>{replace ? 'Vaciar y agregar' : 'Agregar al carrito'}</Text>
            <Text style={styles.actionPrice}>{money(total)}</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    </SafeAreaView>
  </Modal>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  column: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16 },
  header: { minHeight: 64, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 },
  headerTitle: { flex: 1, color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 16 },
  close: { minHeight: 44, minWidth: 64, justifyContent: 'center', alignItems: 'center', borderRadius: 22, backgroundColor: colors.neutral },
  closeText: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 13 },
  scroll: { paddingBottom: 24 },
  body: { gap: 24 },
  productCopy: { gap: 8 },
  name: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 23, lineHeight: 29 },
  description: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 21 },
  basePrice: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 15 },
  group: { gap: 10 },
  groupHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  groupTitle: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 16 },
  optional: { color: colors.muted, backgroundColor: colors.neutral, borderRadius: 10, paddingHorizontal: 9, paddingVertical: 4, fontFamily: 'Plus Jakarta Sans', fontSize: 12 },
  option: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14, minHeight: 56, borderRadius: 16, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  optionSelected: { borderColor: colors.ink },
  checkbox: { width: 22, height: 22, borderRadius: 6, borderWidth: 1.5, borderColor: colors.placeholder, alignItems: 'center', justifyContent: 'center' },
  checkboxSelected: { backgroundColor: colors.action, borderColor: colors.action },
  check: { color: colors.onAction, fontSize: 15 },
  optionName: { flex: 1, color: colors.ink, fontFamily: 'Plus Jakarta Sans', fontSize: 14 },
  optionPrice: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 14 },
  footer: { borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: colors.canvas },
  footerContent: { gap: 12, paddingTop: 12, paddingBottom: 12 },
  quantityRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  stepper: { flexDirection: 'row', alignItems: 'center', borderRadius: 22, backgroundColor: colors.neutral },
  step: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  stepText: { color: colors.ink, fontSize: 23 },
  quantity: { minWidth: 32, textAlign: 'center', color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 16 },
  action: { minHeight: 56, borderRadius: 18, backgroundColor: colors.action, paddingHorizontal: 16, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 },
  actionText: { color: colors.onAction, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 14 },
  actionPrice: { color: colors.onAction, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 16 },
  disabled: { opacity: .45 },
  notice: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 13, lineHeight: 18 },
  replacement: { gap: 4 },
  keep: { minHeight: 44, justifyContent: 'center', alignItems: 'flex-start' },
});
