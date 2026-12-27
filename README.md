# Java Trail

An original, responsive Java learning app inspired by interactive learning platforms. 48 original hands-on lessons across eight modules, beginner through advanced. No npm build step, API keys, accounts, or subscription required.

## Host it on GitHub Pages

1. Create a new GitHub repository (for example, `java-trail`).
2. Upload the contents of this folder to the repository root (not the enclosing folder). Keep `index.html`, `style.css`, `curriculum.js`, and `app.js` together. Include `runner/` and this README for local use.
3. Commit to your `main` branch.
4. Under repository **Settings → Pages**, select **Deploy from a branch**, choose `main` and `/ (root)`, then Save.
5. Open the Pages URL displayed in Settings, typically `https://YOUR-USERNAME.github.io/java-trail/`.

The learning site, reference solutions, progress saving, and editor work as static files. GitHub Pages **does not run Java**. To compile Java and check test cases, start the included local companion runner.

## Mac setup for real Java execution

1. Install a Java 17 or newer JDK (for example Eclipse Temurin) and Python 3.
2. Check Terminal with `java -version`, `javac -version`, and `python3 --version`.
3. Open Terminal in the extracted website folder. Run:

   ```sh
   python3 runner/server.py
   ```

4. Open the URL displayed by the runner (usually http://127.0.0.1:8765). Click **Connect runner** in the site, and paste the random session token printed in Terminal. Click Connect & test.
5. Open a lesson, edit Main.java, choose **Run code** for a single input, or **Check tests** to execute the lesson's test cases and gain XP.

On Windows, use `py -3 runner/server.py` if `python3` is unavailable.

### Use your hosted GitHub Pages frontend with the local runner

Start the runner with the origin of your Pages website, not the full repository URL:

```sh
python3 runner/server.py --origin https://YOUR-USERNAME.github.io
```

Then open your hosted site, click Connect runner and paste the terminal session token. Some browsers or policies block public HTTPS pages from accessing local HTTP services, or require local network access approval. If blocked, use the local site above; the same lessons and runner work there. The runner is **not** deployed through Pages and must be running on the machine doing the exercises. Progress is browser- and origin-specific; it is not synchronized between URLs.

## Security and scope

- The Python runner binds only to loopback, checks the browser origin and a random per-session token, limits concurrency, code size, output, and runtime. It executes Java as the logged-in operating-system user, **not in a security sandbox**. Run only your own trusted code; do not expose it to the internet, share tokens, or use it to grade untrusted code. Use Ctrl+C to stop it.
- Tests compare output and successful termination, ignoring outer whitespace. Passing them does not prove your code uses the technique requested or is correct for every possible input.
- The lessons use Java 17-compatible syntax. The runner prefers javac with --release 17 and can also use the Java source-file launcher with the installed Java version when the compiler module is available.
- Progress is stored in localStorage; draft code is saved per lesson. The runner token is session-only. Clearing browser storage resets progress. No analytics or server-side database.
- Scope is core Java with introductory algorithms, concurrency, and projects; enterprise frameworks such as Spring Boot and database integration are not yet included.
- Editor supports plain-text Java editing, Tab insertion, line numbers, and Ctrl/Command+Enter to run. No IDE-grade completion or debugging.
- Reference solutions can be inspected without connecting a runner.

## Customize

Edit `curriculum.js` to add modules or lessons. Each lesson entry contains title, explanation, example, challenge, starter, solution, expected output or input/output test pairs, and hint. Prefix full Java files with `@`; otherwise a main-method wrapper is applied. Use stable module and lesson positions to preserve existing learners' progress.

All site assets are local. The website can be opened at the local runner address without external network access.
