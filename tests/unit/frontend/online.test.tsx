import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { registerServiceWorker, useOnline } from "../../../frontend/src/utils/online";

function Probe() {
  return <p>{useOnline() ? "online" : "offline"}</p>;
}

describe("[REQ-030] offline, read-only", () => {
  it("follows the browser's online and offline events", () => {
    const onLine = vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
    render(<Probe />);
    expect(screen.getByText("online")).toBeTruthy();
    onLine.mockReturnValue(false);
    act(() => {
      window.dispatchEvent(new Event("offline"));
    });
    expect(screen.getByText("offline")).toBeTruthy();
    onLine.mockRestore();
  });

  it("registers no service worker outside a production build", () => {
    const listen = vi.spyOn(window, "addEventListener");
    registerServiceWorker();
    expect(listen).not.toHaveBeenCalledWith("load", expect.anything());
    listen.mockRestore();
  });
});
