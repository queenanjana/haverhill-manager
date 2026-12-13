import { useQuery, useQueryClient } from "@tanstack/react-query";

import { fetchMe, signOut, type User } from "../api/auth";
import { ApiError } from "../api/client";

export const ME_KEY = ["me"] as const;

/** The signed-in user, or null when signed out (401). */
export function useCurrentUser(): { user: User | null | undefined; loading: boolean } {
  const query = useQuery({
    queryKey: ME_KEY,
    queryFn: async () => {
      try {
        return await fetchMe();
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }
    },
    retry: false,
  });
  return { user: query.data, loading: query.isPending };
}

export function useSetCurrentUser(): (user: User | null) => void {
  const client = useQueryClient();
  return (user) => client.setQueryData(ME_KEY, user);
}

export function useSignOut(): () => Promise<void> {
  const setUser = useSetCurrentUser();
  return async () => {
    await signOut();
    setUser(null);
  };
}
