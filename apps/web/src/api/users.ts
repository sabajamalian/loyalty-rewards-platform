import { apiClient } from "./client";

export interface MeDTO {
  id: string;
  email: string;
  display_name: string;
  phone: string | null;
  created_at: string;
}

export async function fetchMe(): Promise<MeDTO> {
  const { data } = await apiClient.get<MeDTO>("/users/me");
  return data;
}

export async function updateMe(input: Partial<Pick<MeDTO, "display_name" | "phone">>): Promise<MeDTO> {
  const { data } = await apiClient.patch<MeDTO>("/users/me", input);
  return data;
}
