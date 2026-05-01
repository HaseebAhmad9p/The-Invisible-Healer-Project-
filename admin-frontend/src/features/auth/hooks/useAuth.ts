import { useState } from "react";
import { authApi } from "../api/authApi";
import type { AuthCredentials, SignupPayload } from "@/shared/types/api";

export const useAuth = () => {
  const [isLoading, setIsLoading] = useState(false);

  const login = async (credentials: AuthCredentials) => {
    setIsLoading(true);
    try {
      return await authApi.loginUser(credentials);
    } finally {
      setIsLoading(false);
    }
  };

  const signup = async (payload: SignupPayload) => {
    setIsLoading(true);
    try {
      return await authApi.signupUser(payload);
    } finally {
      setIsLoading(false);
    }
  };

  return { login, signup, isLoading };
};
