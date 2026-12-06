import type { ReactNode } from 'react';

/**
 * Latin identifiers (acceptance code, wavelength, file path, cell reference) must read
 * left-to-right inside the RTL layout, without changing the surrounding sentence order.
 */
export default function LatinText({
  children,
  mono = false,
}: {
  children: ReactNode;
  mono?: boolean;
}) {
  return (
    <span
      dir="ltr"
      style={{
        unicodeBidi: 'isolate',
        fontFamily: mono ? 'ui-monospace, SFMono-Regular, Consolas, monospace' : undefined,
      }}
    >
      {children}
    </span>
  );
}
