import { expect, test } from "vitest";
import { short, stamp } from "./service";
test("identifier preview retains eight characters", () =>
  expect(short("ab3456789")).toBe("ab345678"));
test("renders epoch timestamps", () =>
  expect(stamp(1700000000)).not.toContain("Invalid"));
