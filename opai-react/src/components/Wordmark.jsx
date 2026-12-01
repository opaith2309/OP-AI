/* The OPAI text logo: a wide round O, P, A, I and the small raised π, drawn as vector shapes.
   It uses currentColor, so it follows the light/dark theme with no extra image and stays sharp at any size.
   To use exact artwork instead, replace the contents of this one file. */
export default function Wordmark({ height = 20, className = '' }) {
  return (
    <svg className={`wordmark ${className}`.trim()} viewBox="0 12 264 84" width={(height * 264) / 84} height={height}
         fill="none" stroke="currentColor" strokeWidth="7" aria-hidden="true" focusable="false">
      <circle cx="35" cy="60" r="27.5" />
      <path d="M92 90V33.5H111.75A16.25 16.25 0 0 1 111.75 66H92" />
      <path d="M216 30V90" />
      {/* A is filled (not stroked) so its feet and apex are cut flat on the same lines as P and I */}
      <g fill="currentColor" stroke="none">
        <path d="M136.19 90L162.19 30H169.81L195.81 90H188.19L166 38.8L143.81 90Z" />
        <rect x="148" y="66.5" width="36" height="7" />
      </g>
      <path d="M228 16H260M236 16L234 38M252 16C252 26 251 33 257 37" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
