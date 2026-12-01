# PD3 screenshot evidence

Captured on 2026-12-01 using the installed Brave browser in headless mode with
a separate temporary profile. The PNGs are original browser captures. No app
screens or terminal frames were simulated, and no image editing was applied.
The app images show its light theme.

| Image | Report location | Observed evidence |
| --- | --- | --- |
| [01-validation-error.png](01-validation-error.png) | Section 5, screenshot 1 | Local approved Member `pd3member` submits an empty upload. The server returns HTTP 200 with “The submitted file is empty.” beside the file field. |
| [02-blocked-access.png](02-blocked-access.png) | Section 5, screenshot 2 | The same signed-in Member requests the Admin dashboard and receives the custom HTTP 403 page. |
| [03-custom-404.png](03-custom-404.png) | Section 5, screenshot 3 | The live Render site at `https://we-files.onrender.com/pd3-nonexistent-page/` returns the branded HTTP 404 without a traceback. |
| [04-test-output.png](04-test-output.png) | Section 3, test output | Brave displays the complete unedited [captured test log](../checklist-test-results.txt): 182 tests, OK. This is a browser screenshot of real command output, not a terminal screenshot. |

[Capture metadata](capture-results.json) records the browser version, URLs,
HTTP results and SHA-256 of each image. The local flow created one private
folder in the demo account; the rejected empty upload created no file. The
hosted page was accessed with an unauthenticated GET only. No hosted accounts,
deployment settings or records changed.

All four images are embedded at the locations above in the completed
[PD3 PDF](../final/WeFiles-Lastname-Firstname-Section-PD3.pdf) and
[editable Word copy](../final/WeFiles-Lastname-Firstname-Section-PD3.docx).
The PNG bytes embedded in Word match their original capture hashes. The Word
layout removes only empty whitespace around the test-output image so its full
log is readable; the source PNG remains unchanged. Older report copies at the
root of `docs/` are retained separately.
