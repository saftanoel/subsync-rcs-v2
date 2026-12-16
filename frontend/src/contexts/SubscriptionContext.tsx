import React, { useState, useCallback, useEffect } from "react";
import Cookies from "js-cookie";
import type { Subscription } from "@/types/subscription";
import { toast } from "sonner";
import { API_BASE, WS_BASE } from "@/config/api";
import {
  ApiRequestError,
  GraphQLRequestError,
  requestGraphQL,
  requestJsonWithAuth,
} from "@/lib/api";
import { useAuth } from "@/hooks/useAuth";
import { SubscriptionContext } from "@/contexts/subscriptionContextDef";
import type { SubscriptionContextType } from "@/contexts/subscriptionContextDef";

const LIMIT = 10; 

function readCachedSubscriptions(username: string | null): Subscription[] {
  if (!username) return [];
  try {
    const saved = localStorage.getItem(`subsync_data:${username}`);
    if (!saved) return [];
    const parsed: unknown = JSON.parse(saved);
    return Array.isArray(parsed) ? parsed as Subscription[] : [];
  } catch {
    return [];
  }
}

export function SubscriptionProvider({ children }: { children: React.ReactNode }) {
  const { token, user } = useAuth();
  const cacheUsername = user?.username ?? null;
  const [subscriptionState, setSubscriptionState] = useState(() => ({
    username: cacheUsername,
    items: readCachedSubscriptions(cacheUsername),
  }));
  const subscriptions = subscriptionState.username === cacheUsername
    ? subscriptionState.items
    : [];
  const setSubscriptions = useCallback<React.Dispatch<React.SetStateAction<Subscription[]>>>((next) => {
    setSubscriptionState((current) => {
      const currentItems = current.username === cacheUsername
        ? current.items
        : readCachedSubscriptions(cacheUsername);
      return {
        username: cacheUsername,
        items: typeof next === "function" ? next(currentItems) : next,
      };
    });
  }, [cacheUsername]);

  const [serverConfirmedForToken, setServerConfirmedForToken] = useState<string | null>(null);
  const isShowingCachedData = subscriptions.length > 0 && serverConfirmedForToken !== token;

  useEffect(() => {
    if (subscriptionState.username !== cacheUsername) {
      setSubscriptionState({
        username: cacheUsername,
        items: readCachedSubscriptions(cacheUsername),
      });
    }
  }, [cacheUsername, subscriptionState.username]);

  useEffect(() => {
    if (cacheUsername && subscriptionState.username === cacheUsername) {
      localStorage.setItem(
        `subsync_data:${cacheUsername}`,
        JSON.stringify(subscriptionState.items),
      );
    }
  }, [cacheUsername, subscriptionState]);

  const [isOnline, setIsOnline] = useState(navigator.onLine); // Inițializăm cu starea reală a browserului
  const [sortColumn, setSortColumnState] = useState<string>(() => Cookies.get("subsync_sort") || "serviceName");
  
  const [skip, setSkip] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  
  // Prefetching
  const [prefetchedData, setPrefetchedData] = useState<Subscription[]>([]);

  useEffect(() => {
    setSkip(0);
    setHasMore(true);
    setIsLoading(false);
    setPrefetchedData([]);
    setServerConfirmedForToken(null);
  }, [cacheUsername, token]);

  const fetchFromGraphQL = async (currentSkip: number) => {
    // Dacă browserul ne zice că e offline, nici nu mai încercăm fetch-ul
    if (!navigator.onLine) {
        throw new Error("The browser is offline.");
    }

    const query = `
      query SubscriptionsPage($skip: Int!, $limit: Int!) {
        allSubscriptions(skip: $skip, limit: $limit) {
          id
          serviceName
          category
          monthlyCost
          billingCycle
          nextPayment
          valueRating
          payments { id amount date }
        }
      }
    `;

    const data = await requestGraphQL<{ allSubscriptions: Subscription[] }>(query, {
      skip: currentSkip,
      limit: LIMIT,
    });
    return data.allSubscriptions;
  };

  const syncWithServer = useCallback(async (isLoadMore = false, currentSkip = 0, isPrefetch = false) => {
    if (!isLoadMore && !isPrefetch) {
      setServerConfirmedForToken(null);
    }
    try {
      if (!isPrefetch) setIsLoading(true); 
      
      const serverData = await fetchFromGraphQL(currentSkip);
      
      if (isPrefetch) {
        setPrefetchedData(serverData);
        return true;
      }

      if (serverData.length < LIMIT) {
        setHasMore(false);
        if (isLoadMore) toast.info("You've reached the end of your subscriptions.");
      } else {
        setHasMore(true);
      }

      setSubscriptions(prev => {
        const newData = isLoadMore ? [...prev, ...serverData] : serverData;
        const uniqueData = Array.from(new Map(newData.map(item => [item.id, item])).values());
        return uniqueData as Subscription[];
      });

      setServerConfirmedForToken(token);
      setIsOnline(true);
      return true;
    } catch (error) {
      if (error instanceof GraphQLRequestError && error.kind !== "network") {
        toast.error(error.message);
      }
      if (!isPrefetch) {
        setIsOnline(error instanceof GraphQLRequestError && error.kind !== "network");
      }
      return false;
    } finally {
      if (!isPrefetch) setIsLoading(false);
    }
  }, [setSubscriptions, token]);

  // --- FIX PENTRU NETWORK (F12 Offline) ---
  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      toast.success("Connection restored. Syncing your data...");
      syncWithServer(false, 0); // Re-sincronizăm prima pagină când revine netul
    };

    const handleOffline = () => {
      setIsOnline(false);
      toast.error("You are offline. Subscription changes will not be saved until the server is reachable.");
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [syncWithServer]); // Se rulează o singură dată la mount, plus când se schimbă syncWithServer


  const loadMore = useCallback(() => {
    if (!isLoading && hasMore && isOnline) {
      const nextSkip = skip + LIMIT;
      if (prefetchedData.length > 0) {
        setSubscriptions(prev => {
          const newData = [...prev, ...prefetchedData];
          const uniqueData = Array.from(new Map(newData.map(item => [item.id, item])).values());
          return uniqueData as Subscription[];
        });
        setSkip(nextSkip);
        setPrefetchedData([]); 
        syncWithServer(false, nextSkip + LIMIT, true); 
      } else {
        setSkip(nextSkip);
        syncWithServer(true, nextSkip, false);
      }
    }
  }, [skip, isLoading, hasMore, isOnline, prefetchedData, syncWithServer]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: NodeJS.Timeout;

    const connectAndSync = async () => {
      if (!token) return;
      if (!navigator.onLine) {
        reconnectTimer = setTimeout(connectAndSync, 5000);
        return;
      }

      setSkip(0);
      const serverIsUp = await syncWithServer(false, 0);

      if (!serverIsUp) {
        reconnectTimer = setTimeout(connectAndSync, 5000);
        return;
      }

      syncWithServer(false, LIMIT, true);

      ws = new WebSocket(`${WS_BASE}/ws?token=${encodeURIComponent(token)}`);

      ws.onopen = () => setIsOnline(true);

      ws.onmessage = (event) => {
        const noulAbonament = JSON.parse(event.data);
        if (!noulAbonament.payments) noulAbonament.payments = [];
        setSubscriptions((prev) => {
          if (prev.some(s => s.id === noulAbonament.id)) return prev;
          return [noulAbonament, ...prev]; 
        });
      };

      ws.onclose = () => {
        setIsOnline(false);
        reconnectTimer = setTimeout(connectAndSync, 5000);
      };
      
      ws.onerror = () => { if (ws?.readyState === WebSocket.OPEN) ws.close(); };
    };

    connectAndSync();

    return () => {
      clearTimeout(reconnectTimer);
      if (ws) ws.close();
    };
  }, [syncWithServer, token]);

  // Mutations change React state only after the backend confirms persistence.
  const addSubscription = useCallback(async (sub: Omit<Subscription, "id">) => {
    try {
      const payload = { ...sub };
      delete payload.payments;
      const created = await requestJsonWithAuth<Subscription>(`${API_BASE}/subscriptions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      setSubscriptions(prev => [created, ...prev.filter(item => item.id !== created.id)]);
      setIsOnline(true);
      return true;
    } catch (error) {
      if (error instanceof ApiRequestError) {
        setIsOnline(error.kind !== "network");
        toast.error(error.message);
      } else {
        toast.error("The subscription could not be created. Try again.");
      }
      return false;
    }
  }, [setSubscriptions]);

  const updateSubscription = useCallback(async (id: string, updates: Partial<Omit<Subscription, "id">>) => {
    try {
      const { payments, ...updateBody } = updates;
      if (Object.keys(updateBody).length === 0 && payments !== undefined) {
        // PaymentHistory calls this after its GraphQL mutation has succeeded.
        setSubscriptions(prev => prev.map(item => item.id === id ? { ...item, payments } : item));
        return true;
      }

      const updated = await requestJsonWithAuth<Subscription>(`${API_BASE}/subscriptions/${encodeURIComponent(id)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(updateBody),
      });
      setSubscriptions(prev => prev.map(item => item.id === id ? updated : item));
      setIsOnline(true);
      return true;
    } catch (error) {
      if (error instanceof ApiRequestError) {
        setIsOnline(error.kind !== "network");
        toast.error(error.message);
      } else {
        toast.error("The subscription could not be updated. Try again.");
      }
      return false;
    }
  }, [setSubscriptions]);

  const deleteSubscription = useCallback(async (id: string) => {
    try {
      await requestJsonWithAuth<void>(`${API_BASE}/subscriptions/${encodeURIComponent(id)}`, {
        method: "DELETE",
      });
      setSubscriptions(prev => prev.filter(item => item.id !== id));
      setIsOnline(true);
      return true;
    } catch (error) {
      if (error instanceof ApiRequestError) {
        setIsOnline(error.kind !== "network");
        toast.error(error.message);
      } else {
        toast.error("The subscription could not be deleted. Try again.");
      }
      return false;
    }
  }, [setSubscriptions]);

  const getSubscription = useCallback((id: string) => subscriptions.find(s => s.id === id), [subscriptions]);

  const setSortColumn = useCallback((col: string) => {
    setSortColumnState(col);
    Cookies.set("subsync_sort", col, { expires: 365 });
  }, []);

  return (
    <SubscriptionContext.Provider value={{ 
      subscriptions, isOnline, isShowingCachedData, addSubscription, updateSubscription, deleteSubscription,
      getSubscription, sortColumn, setSortColumn, hasMore, loadMore, isLoading 
    }}>
      {children}
    </SubscriptionContext.Provider>
  );
}
