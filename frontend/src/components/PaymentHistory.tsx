import React, { useState } from "react";
import { toast } from "sonner";
import { History, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useSubscriptions } from "@/hooks/useSubscriptions";
import { GraphQLRequestError, requestGraphQL } from "@/lib/api";

interface Payment {
  id: string;
  amount: number;
  date: string;
}

interface PaymentHistoryProps {
  subscriptionId: string;
  payments: Payment[];
}

export function PaymentHistory({ subscriptionId, payments: initialPayments }: PaymentHistoryProps) {
  const [payments, setPayments] = useState<Payment[]>(initialPayments || []);
  const [newAmount, setNewAmount] = useState("");
  const [newDate, setNewDate] = useState("");
  
  // 2. EXTRAGEM FUNCȚIA DE UPDATE DIN CONTEXT
  const { updateSubscription } = useSubscriptions();

  const totalPaid = payments.reduce((sum, payment) => sum + payment.amount, 0);

  const handleAddPayment = async () => {
    if (!newAmount || !newDate) {
      toast.error("Enter both an amount and a date.");
      return;
    }

    const amount = Number.parseFloat(newAmount);
    if (!Number.isFinite(amount) || amount <= 0) {
      toast.error("Enter a valid amount greater than zero.");
      return;
    }

    const query = `
      mutation AddPayment($subscriptionId: String!, $amount: Float!, $date: String!) {
        addPayment(subscriptionId: $subscriptionId, amount: $amount, date: $date) {
          id
          amount
          date
        }
      }
    `;

    try {
      const data = await requestGraphQL<{ addPayment: Payment }>(query, {
        subscriptionId,
        amount,
        date: newDate,
      });

      const newPaymentFromServer = data.addPayment;
      const updatedPayments = [newPaymentFromServer, ...payments];
      
      // Actualizăm interfața locală
      setPayments(updatedPayments);
      
      // 3. AICI E SECRETUL: Trimitem lista actualizată în "Creierul" global ca să fie salvată și la refresh!
      updateSubscription(subscriptionId, { payments: updatedPayments });
      
      setNewAmount("");
      setNewDate("");
      toast.success("Payment saved.");
      
    } catch (error) {
      toast.error(
        error instanceof GraphQLRequestError
          ? error.message
          : "The payment could not be saved. Check your connection and try again.",
      );
    }
  };

  const handleDeletePayment = async (paymentId: string) => {
    const query = `
      mutation DeletePayment($subscriptionId: String!, $paymentId: String!) {
        deletePayment(subscriptionId: $subscriptionId, paymentId: $paymentId)
      }
    `;

    try {
      const data = await requestGraphQL<{ deletePayment: boolean }>(query, {
        subscriptionId,
        paymentId,
      });
      
      if (!data.deletePayment) {
        toast.error("This payment no longer exists or is not available to you.");
        return;
      }

      const updatedPayments = payments.filter((p) => p.id !== paymentId);
      
      // Actualizăm interfața locală
      setPayments(updatedPayments);
      
      // actualizam globalul cu noua lista de payments
      updateSubscription(subscriptionId, { payments: updatedPayments });
      
      toast.info("Payment permanently deleted.");
      
    } catch (error) {
      toast.error(
        error instanceof GraphQLRequestError
          ? error.message
          : "The payment could not be deleted. Check your connection and try again.",
      );
    }
  };

  return (
    <div className="mt-8 border-t border-border pt-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-primary" />
          <h3 className="font-display text-lg font-bold">Payment History</h3>
        </div>
        <div className="text-sm font-medium">
          Total paid: <span className="text-primary font-bold">${totalPaid.toFixed(2)}</span>
        </div>
      </div>

      <div className="flex gap-2 mb-4 bg-secondary/30 p-3 rounded-xl border border-border">
        <input
          type="number"
          placeholder="Amount ($)"
          aria-label="Payment amount"
          className="flex-1 bg-background border border-border rounded-md px-3 py-1.5 text-sm outline-none focus:border-primary"
          value={newAmount}
          onChange={(e) => setNewAmount(e.target.value)}
        />
        <input
          type="date"
          aria-label="Payment date"
          className="flex-1 bg-background border border-border rounded-md px-3 py-1.5 text-sm outline-none focus:border-primary [color-scheme:dark]"
          value={newDate}
          onChange={(e) => setNewDate(e.target.value)}
        />
        <Button onClick={handleAddPayment} size="sm" className="gap-1">
          <Plus className="h-4 w-4" /> Add Payment
        </Button>
      </div>

      <div className="space-y-2 max-h-40 overflow-y-auto pr-2 custom-scrollbar">
        {payments.length === 0 ? (
          <p className="text-center text-sm text-muted-foreground py-4">
            No payments recorded for this subscription yet.
          </p>
        ) : (
          payments.map((p) => (
            <div
              key={p.id}
              className="flex items-center justify-between rounded-lg bg-secondary/50 px-4 py-2 border border-border"
            >
              <span className="text-sm text-muted-foreground font-medium">{p.date}</span>
              <div className="flex items-center gap-4">
                <span className="font-bold text-primary">${p.amount.toFixed(2)}</span>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 text-destructive hover:bg-destructive/20 hover:text-destructive"
                  onClick={() => handleDeletePayment(p.id)}
                  aria-label={`Delete payment of $${p.amount.toFixed(2)} on ${p.date}`}
                  title="Delete payment"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
