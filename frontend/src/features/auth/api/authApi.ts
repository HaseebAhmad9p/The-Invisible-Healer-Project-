import { httpClient } from "@/api/httpClient";
import { isMockApi } from "@/api/config";
import type { AuthCredentials, SignupPayload } from "@/shared/types/api";

type AuthResponse = {
  token: string;
  user: {
    name: string;
    email: string;
  };
};

const mockResponse: AuthResponse = {
  token: "mock-token",
  user: { name: "Wellness Seeker", email: "you@example.com" },
};

export const authApi = {
  async loginUser(payload: AuthCredentials): Promise<AuthResponse> {
    if (isMockApi) {
      return new Promise((resolve) => window.setTimeout(() => resolve(mockResponse), 400));
    }

    return httpClient.post<AuthResponse>("/auth/login", payload);
  },

  async signupUser(payload: SignupPayload): Promise<AuthResponse> {
    if (isMockApi) {
      return new Promise((resolve) => window.setTimeout(() => resolve(mockResponse), 400));
    }

    return httpClient.post<AuthResponse>("/auth/signup", payload);
  },
};
