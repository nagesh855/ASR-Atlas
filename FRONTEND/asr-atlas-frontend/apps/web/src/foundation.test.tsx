import { describe, expect, it } from "vitest";
import { I18nextProvider } from "react-i18next";
import { createAtlasI18n, supportedLanguages } from "@asr-atlas/i18n";
import { renderToStaticMarkup } from "react-dom/server";
import { Badge, Breadcrumb, Button, Pagination, StatCard } from "@asr-atlas/shared-ui";

const i18nRuntime = createAtlasI18n({ getItem: () => "en", setItem: () => undefined });

describe("frontend foundation", () => {
  it("provides the three required languages", () => {
    expect(supportedLanguages).toEqual(["te", "en", "hi"]);
  });

  it("renders accessible design-system primitives", () => {
    const markup = renderToStaticMarkup(
      <I18nextProvider i18n={i18nRuntime.i18n}>
        <>
          <Breadcrumb items={[{ label: "ITDA Paderu", href: "#" }, { label: "Overview" }]} />
          <Badge tone="green">On track</Badge>
          <Button>Continue</Button>
          <Pagination page={1} totalPages={3} onPageChange={() => undefined} />
          <StatCard label="Tracked assets" value="128" tone="blue" />
        </>
      </I18nextProvider>,
    );

    expect(markup).toContain("Breadcrumb");
    expect(markup).toContain("On track");
    expect(markup).toContain("Continue");
    expect(markup).toContain("Page");
    expect(markup).toContain("Tracked assets");
  });
});
