## ADDED Requirements

### Requirement: Project scaffolding

The system SHALL scaffold a new React 18 + TypeScript project using Vite as the build tool.

#### Scenario: Vite project creation
- **WHEN** the project is scaffolded
- **THEN** it SHALL use Vite with the React TypeScript template

#### Scenario: TypeScript configuration
- **WHEN** the project is created
- **THEN** it SHALL include a `tsconfig.json` with strict mode enabled
- **AND** path aliases SHALL be configured (`@/` mapping to `src/`)

---

### Requirement: Feature-based directory structure

The system SHALL organize source code using a feature-based module structure.

#### Scenario: Feature module structure
- **WHEN** a new feature module is created
- **THEN** it SHALL follow the pattern `src/features/{name}/{components,hooks,services,types,pages}/`
- **AND** each subdirectory SHALL contain only files relevant to that concern

#### Scenario: Shared code directory
- **WHEN** code is common across features
- **THEN** it SHALL be placed in `src/shared/{services,components,hooks}/`

---

### Requirement: Git ignore configuration

The system SHALL include a `.gitignore` file that excludes `node_modules/`, build output (`dist/`), environment files (`.env.local`, `.env.*.local`), and IDE-specific directories.

#### Scenario: Standard ignores
- **WHEN** `git status` is run
- **THEN** `node_modules/`, `dist/`, `.env.local`, and `.env.*.local` SHALL NOT appear

---

### Requirement: Package dependencies

The system SHALL declare all required npm dependencies in `package.json`.

#### Scenario: Runtime dependencies
- **WHEN** the project dependencies are listed
- **THEN** the following SHALL be declared: `react@^18`, `react-dom@^18`, `react-router-dom@^6`, `@tanstack/react-query`, `react-hook-form`, `@hookform/resolvers`, `zod`, `axios`, `lucide-react`
- **AND** `tailwindcss@^3` with `postcss` and `autoprefixer` SHALL be declared

#### Scenario: Dev dependencies
- **WHEN** dev dependencies are listed
- **THEN** the following SHALL be declared: `typescript`, `@types/react`, `@types/react-dom`, `vite`, `@vitejs/plugin-react`, `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`

---

### Requirement: Tailwind CSS configuration

The system SHALL configure Tailwind CSS v3 with PostCSS.

#### Scenario: Tailwind config
- **WHEN** the project builds
- **THEN** Tailwind CSS SHALL be configured via `tailwind.config.js` with content paths scanning `./src/**/*.{ts,tsx}`
- **AND** PostCSS SHALL be configured via `postcss.config.js`

#### Scenario: Base styles
- **WHEN** the application loads
- **THEN** `src/index.css` SHALL include the Tailwind directives (`@tailwind base; @tailwind components; @tailwind utilities;`)
