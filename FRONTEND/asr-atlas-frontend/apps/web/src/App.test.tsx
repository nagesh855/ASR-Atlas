/** @vitest-environment jsdom */
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen } from "./test-utils";
import App from "./App";
import { mockAuthAdapter } from "./auth/mockAuthAdapter";

describe("application route integration", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(async () => {
    cleanup();
    await mockAuthAdapter.logout();
  });

  it("redirects protected dashboard routes to login when there is no session", async () => {
    window.history.replaceState({}, "", "/dashboard");
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Sign in to ASR ATLAS" }),
    ).toBeInTheDocument();
  });

  it("redirects a session without the required permission", async () => {
    await mockAuthAdapter.login("viewer", "password123", false);
    window.history.replaceState({}, "", "/users");
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Access not authorized" }),
    ).toBeInTheDocument();
  });

  it("signs in to the demonstration, loads a route, and signs out", async () => {
    window.history.replaceState({}, "", "/login");
    render(<App />);

    fireEvent.change(screen.getByLabelText("Email or username"), {
      target: { value: "super.admin" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "password1234" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Infrastructure monitoring" }),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(document.getElementById("primary-navigation")).toHaveClass("is-collapsed");
    fireEvent.click(screen.getByRole("button", { name: "Expand sidebar" }));

    fireEvent.change(screen.getByRole("searchbox", { name: "Search sections" }), {
      target: { value: "Settings" },
    });
    fireEvent.click(await screen.findByRole("button", { name: "Settings" }));
    expect(await screen.findByRole("heading", { name: "Settings" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Super Admin/ }));
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    expect(
      await screen.findByRole("heading", { name: "Sign in to ASR ATLAS" }),
    ).toBeInTheDocument();
  });
});
