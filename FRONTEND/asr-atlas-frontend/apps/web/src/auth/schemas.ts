import { z } from "zod";

export const loginSchema = z.object({
  identifier: z
    .string()
    .trim()
    .min(3, "validation.identifierRequired")
    .max(254, "validation.identifierTooLong"),
  password: z.string().min(12, "validation.passwordMin").max(128, "validation.passwordTooLong"),
  remember: z.boolean(),
});

export const forgotPasswordSchema = z.object({
  identifier: z
    .string()
    .trim()
    .min(3, "validation.identifierRequired")
    .max(254, "validation.identifierTooLong"),
});

export type LoginValues = z.infer<typeof loginSchema>;
export type ForgotPasswordValues = z.infer<typeof forgotPasswordSchema>;
