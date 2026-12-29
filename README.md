# Vat Package Registry

The packages you see in the **Marketplace** of Burnin and in `vat search`.

This repository holds no package contents. Each release is one small file that says where to
download it:

```text
packages/<name>/<version>.toml
```

## Install a package

In Burnin: **Packages → Marketplace → Install**. Or on the command line:

```bash
vat search nuke
vat install nuke-gizmos
```

## Publish a package

1. Put your package in a **public** git repository, such as on GitHub.
2. Fill in `description`, `license` and `tags` in its `Vat.toml`, and add a `README.md`. People see
   these in the Marketplace.

   ```toml
   [package]
   name = "nuke-gizmos"
   version = "1.0.0"
   description = "Comp gizmos with previews"
   license = "MIT"
   tags = ["nuke", "comp", "python"]
   ```

3. Set your GitHub user name once: in Burnin under **Packages → Settings**, or with
   `vat config set user your-github-user`.
4. Commit and push everything.
5. In Burnin press **Publish… → Marketplace**, or run `vat publish --marketplace`. It checks the
   package and gives you a GitHub page with the file filled in.
6. Signed in to GitHub with that same account, press **Propose changes**, then **Create pull request**.

The package appears in the Marketplace once the pull request is merged.

For a new version, raise `version` in `Vat.toml` and publish again.

## Rules

- Don't write or edit the files here by hand. `vat` creates them.
- A published version never changes. Publish a new version to fix something.
- A name belongs to the GitHub account that published it first. A check refuses pull requests from
  any other account.
- Packages can't contain symbolic links, git submodules or Git LFS files.
- Only publish what you are allowed to share. No commercial software, licenses or passwords.

A release is tied to one git commit and a checksum, so what people install is exactly what was
published.
