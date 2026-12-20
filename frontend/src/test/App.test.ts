import { render, screen } from "@testing-library/vue";
import { describe, expect, it } from "vitest";
import App from "../App.vue";

describe("BioCompute Vue App", () => {
  it("renders BioCompute Sign-In and demo researcher login button", () => {
    localStorage.clear();
    render(App);
    expect(screen.getByText(/BioCompute Sign-In/i)).toBeInTheDocument();
    expect(screen.getByText(/Sign in with Demo Researcher/i)).toBeInTheDocument();
  });
});
