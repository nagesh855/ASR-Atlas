/** @vitest-environment jsdom */
import { beforeEach, describe, expect, it } from "vitest";
import { forgotPasswordSchema, loginSchema } from "./schemas";
import { mockAuthAdapter } from "./mockAuthAdapter";

describe("Phase 3 authentication foundation", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  it("validates login identifiers and passwords", () => {
    expect(
      loginSchema.safeParse({ identifier: "", password: "short", remember: false }).success,
    ).toBe(false);
    expect(
      loginSchema.safeParse({ identifier: "field.user", password: "password1234", remember: true })
        .success,
    ).toBe(true);
  });

  it("validates forgot-password identifiers", () => {
    expect(forgotPasswordSchema.safeParse({ identifier: "" }).success).toBe(false);
    expect(forgotPasswordSchema.safeParse({ identifier: "user@example.com" }).success).toBe(true);
  });

  it("creates role and permission data from the mock adapter", async () => {
    const session = await mockAuthAdapter.login("field.engineer", "password1234", false);
    expect(session.user.roles).toContain("field_engineer");
    expect(session.user.permissions).toContain("inspections:create");
    expect(await mockAuthAdapter.getSession()).not.toBeNull();
  });

  it("clears the mock session on logout", async () => {
    await mockAuthAdapter.login("viewer", "password1234", false);
    await mockAuthAdapter.logout();
    expect(await mockAuthAdapter.getSession()).toBeNull();
  });

  it("rejects the mock invalid-password sentinel", async () => {
    await expect(mockAuthAdapter.login("district.officer", "invalid", false)).rejects.toThrow(
      "could not be verified",
    );
  });
});
