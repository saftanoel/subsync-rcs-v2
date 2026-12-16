import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { PaymentHistory } from "@/components/PaymentHistory";

const mocks = vi.hoisted(() => ({
  toastError: vi.fn(),
  toastSuccess: vi.fn(),
  toastInfo: vi.fn(),
  updateSubscription: vi.fn(),
  requestGraphQL: vi.fn(),
}));

vi.mock("sonner", () => ({
  toast: { error: mocks.toastError, success: mocks.toastSuccess, info: mocks.toastInfo },
}));

vi.mock("@/hooks/useSubscriptions", () => ({
  useSubscriptions: () => ({ updateSubscription: mocks.updateSubscription }),
}));

vi.mock("@/lib/api", () => ({
  GraphQLRequestError: class GraphQLRequestError extends Error {},
  requestGraphQL: mocks.requestGraphQL,
}));

describe("PaymentHistory (English UI)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the heading, form controls and empty state in English", () => {
    render(<PaymentHistory subscriptionId="sub-a" payments={[]} />);

    expect(screen.getByRole("heading", { name: "Payment History" })).toBeTruthy();
    expect(screen.getByText(/Total paid:/)).toBeTruthy();
    expect(screen.getByPlaceholderText("Amount ($)")).toBeTruthy();
    expect(screen.getByLabelText("Payment amount")).toBeTruthy();
    expect(screen.getByLabelText("Payment date")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Add Payment" })).toBeTruthy();
    expect(screen.getByText("No payments recorded for this subscription yet.")).toBeTruthy();
  });

  it("shows English validation messages without calling the API", () => {
    render(<PaymentHistory subscriptionId="sub-a" payments={[]} />);

    fireEvent.click(screen.getByRole("button", { name: "Add Payment" }));
    expect(mocks.toastError).toHaveBeenLastCalledWith("Enter both an amount and a date.");

    fireEvent.change(screen.getByLabelText("Payment amount"), { target: { value: "0" } });
    fireEvent.change(screen.getByLabelText("Payment date"), { target: { value: "2026-12-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Add Payment" }));
    expect(mocks.toastError).toHaveBeenLastCalledWith("Enter a valid amount greater than zero.");

    expect(mocks.requestGraphQL).not.toHaveBeenCalled();
  });

  it("confirms a saved payment and a deleted payment in English", async () => {
    mocks.requestGraphQL
      .mockResolvedValueOnce({ addPayment: { id: "pay-new", amount: 12.5, date: "2026-12-01" } })
      .mockResolvedValueOnce({ deletePayment: true });

    render(<PaymentHistory subscriptionId="sub-a" payments={[]} />);

    fireEvent.change(screen.getByLabelText("Payment amount"), { target: { value: "12.5" } });
    fireEvent.change(screen.getByLabelText("Payment date"), { target: { value: "2026-12-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Add Payment" }));

    await waitFor(() => expect(mocks.toastSuccess).toHaveBeenCalledWith("Payment saved."));

    const deleteButton = screen.getByRole("button", { name: "Delete payment of $12.50 on 2026-12-01" });
    fireEvent.click(deleteButton);

    await waitFor(() => expect(mocks.toastInfo).toHaveBeenCalledWith("Payment permanently deleted."));
    expect(screen.getByText("No payments recorded for this subscription yet.")).toBeTruthy();
  });

  it("uses an English fallback when saving fails for a non-GraphQL reason", async () => {
    mocks.requestGraphQL.mockRejectedValueOnce(new TypeError("fetch failed"));

    render(<PaymentHistory subscriptionId="sub-a" payments={[]} />);

    fireEvent.change(screen.getByLabelText("Payment amount"), { target: { value: "5" } });
    fireEvent.change(screen.getByLabelText("Payment date"), { target: { value: "2026-12-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Add Payment" }));

    await waitFor(() =>
      expect(mocks.toastError).toHaveBeenCalledWith(
        "The payment could not be saved. Check your connection and try again.",
      ),
    );
  });
});
