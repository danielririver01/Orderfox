import { useLocalSearchParams } from 'expo-router';
import { CustomerGate } from '../../components/customer-session';
import { PaymentScreen } from '../../components/payment-screen';

/** C10 · Pago y resultado del pedido. */
export default function PaymentRoute() {
  const params = useLocalSearchParams<{ orderId?: string | string[] }>();
  const raw = Array.isArray(params.orderId) ? params.orderId[0] : params.orderId;
  const orderId = Number(raw);
  return <CustomerGate title="Pago">
    <PaymentScreen orderId={Number.isInteger(orderId) ? orderId : 0} />
  </CustomerGate>;
}
