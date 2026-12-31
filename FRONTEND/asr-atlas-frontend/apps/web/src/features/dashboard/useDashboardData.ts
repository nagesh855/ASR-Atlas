import { useQuery } from "@tanstack/react-query";
import { getDashboardData } from "./demoData";

export function useDashboardData() {
  return useQuery({
    queryKey: ["dashboard", "demo"],
    queryFn: getDashboardData,
    staleTime: 30_000,
  });
}
