"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { StoreHydration } from "@/components/StoreHydration";
import { ToastHost } from "@/components/common/ToastHost";
import { ApiWakeProvider } from "@/providers/ApiWakeProvider";

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <ApiWakeProvider>
        <StoreHydration />
        <ToastHost />
        {children}
      </ApiWakeProvider>
    </QueryClientProvider>
  );
}
