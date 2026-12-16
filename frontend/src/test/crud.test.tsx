import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { Subscription } from "@/types/subscription";
import { SubscriptionProvider } from "@/contexts/SubscriptionContext";
import { useSubscriptions } from "@/hooks/useSubscriptions";

const mocks = vi.hoisted(() => ({
  toastError: vi.fn(),
  auth: {
    token: null as string | null,
    user: { username: "user-a" },
  },
}));

vi.mock("sonner", () => ({
  toast: { error: mocks.toastError, info: vi.fn(), success: vi.fn() },
}));

vi.mock("@/hooks/useAuth", () => ({
  useAuth: () => mocks.auth,
}));

const cachedSubscription: Subscription = {
  id: "sub-a",
  serviceName: "Video Plan",
  category: "Entertainment",
  monthlyCost: 12.5,
  billingCycle: "Monthly",
  nextPayment: "2026-12-01",
  valueRating: 4,
  payments: [],
};

const newSubscription = {
  serviceName: "Music Plan",
  category: "Music",
  monthlyCost: 8.99,
  billingCycle: "Monthly" as const,
  nextPayment: "2026-12-05",
  valueRating: 5,
};

function response(status: number, body?: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response;
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((resolvePromise) => {
    resolve = resolvePromise;
  });
  return { promise, resolve };
}

function CrudHarness() {
  const {
    subscriptions,
    addSubscription,
    updateSubscription,
    deleteSubscription,
  } = useSubscriptions();

  return (
    <div>
      <output data-testid="subscriptions">{JSON.stringify(subscriptions)}</output>
      <button onClick={() => void addSubscription(newSubscription)}>Add</button>
      <button
        onClick={() => void updateSubscription("sub-a", { serviceName: "Updated Plan" })}
      >
        Update
      </button>
      <button onClick={() => void deleteSubscription("sub-a")}>Delete</button>
    </div>
  );
}

function renderCrudHarness() {
  return render(
    <SubscriptionProvider>
      <CrudHarness />
    </SubscriptionProvider>,
  );
}

function currentSubscriptions(): Subscription[] {
  return JSON.parse(screen.getByTestId("subscriptions").textContent ?? "[]") as Subscription[];
}

describe("subscription persistence", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem("subsync_token", "test-token");
    window.localStorage.setItem(
      "subsync_data:user-a",
      JSON.stringify([cachedSubscription]),
    );
    mocks.toastError.mockReset();
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows an added row only after the server confirms creation", async () => {
    const pending = deferred<Response>();
    vi.mocked(fetch).mockReturnValue(pending.promise);
    renderCrudHarness();

    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    expect(currentSubscriptions()).toEqual([cachedSubscription]);

    const created: Subscription = { ...newSubscription, id: "server-created", payments: [] };
    pending.resolve(response(201, created));

    await waitFor(() => {
      expect(currentSubscriptions()).toEqual([created, cachedSubscription]);
    });
  });

  it("does not report or cache a failed network create as saved", async () => {
    vi.mocked(fetch).mockRejectedValue(new TypeError("network unavailable"));
    renderCrudHarness();

    fireEvent.click(screen.getByRole("button", { name: "Add" }));

    await waitFor(() => expect(mocks.toastError).toHaveBeenCalledWith(
      "Could not reach the server. Check your connection and try again.",
    ));
    expect(currentSubscriptions()).toEqual([cachedSubscription]);
    expect(JSON.parse(window.localStorage.getItem("subsync_data:user-a") ?? "[]"))
      .toEqual([cachedSubscription]);
  });

  it("preserves the visible row when the server rejects an update", async () => {
    vi.mocked(fetch).mockResolvedValue(response(404));
    renderCrudHarness();

    fireEvent.click(screen.getByRole("button", { name: "Update" }));

    await waitFor(() => expect(mocks.toastError).toHaveBeenCalledWith(
      "This subscription no longer exists or is not available to you.",
    ));
    expect(currentSubscriptions()).toEqual([cachedSubscription]);
    expect(JSON.parse(window.localStorage.getItem("subsync_data:user-a") ?? "[]"))
      .toEqual([cachedSubscription]);
  });

  it("keeps a row when the server denies its deletion", async () => {
    vi.mocked(fetch).mockResolvedValue(response(403));
    renderCrudHarness();

    fireEvent.click(screen.getByRole("button", { name: "Delete" }));

    await waitFor(() => expect(mocks.toastError).toHaveBeenCalledWith(
      "You are not allowed to change this subscription.",
    ));
    expect(currentSubscriptions()).toEqual([cachedSubscription]);
    expect(JSON.parse(window.localStorage.getItem("subsync_data:user-a") ?? "[]"))
      .toEqual([cachedSubscription]);
  });

  it("removes a row only after a successful delete response", async () => {
    const pending = deferred<Response>();
    vi.mocked(fetch).mockReturnValue(pending.promise);
    renderCrudHarness();

    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect(currentSubscriptions()).toEqual([cachedSubscription]);

    pending.resolve(response(204));

    await waitFor(() => expect(currentSubscriptions()).toEqual([]));
    await waitFor(() => expect(
      JSON.parse(window.localStorage.getItem("subsync_data:user-a") ?? "[]"),
    ).toEqual([]));
  });
});
