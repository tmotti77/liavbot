@echo off
echo Setting up frontend dependencies...

cd frontend

echo Installing dependencies...
npm install @tanstack/react-query @tanstack/react-query-devtools @hookform/resolvers axios react-hook-form react-router-dom zod @radix-ui/react-dialog @radix-ui/react-dropdown-menu @radix-ui/react-slot class-variance-authority clsx tailwind-merge tailwindcss-animate lucide-react date-fns next-themes

echo Installing dev dependencies...
npm install -D @types/node @types/react @types/react-dom @typescript-eslint/eslint-plugin @typescript-eslint/parser autoprefixer eslint eslint-config-prettier eslint-plugin-import eslint-plugin-jsx-a11y eslint-plugin-prettier eslint-plugin-react eslint-plugin-react-hooks eslint-plugin-simple-import-sort postcss prettier prettier-plugin-tailwindcss tailwindcss

echo Creating necessary directories...
mkdir src\lib
mkdir src\components\ui

echo Setup complete!
echo.
echo Next steps:
echo 1. Run 'npm run dev' to start the development server
echo 2. Open http://localhost:5173 in your browser
