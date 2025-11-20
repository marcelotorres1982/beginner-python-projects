<?php
if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES, 'UTF-8');
}

function redirect(string $path): void
{
    header('Location: ' . $path);
    exit;
}

function flash(string $type = null, string $message = null): ?array
{
    if ($type !== null && $message !== null) {
        $_SESSION['flash'] = ['type' => $type, 'message' => $message];
        return null;
    }
    if (!isset($_SESSION['flash'])) {
        return null;
    }
    $data = $_SESSION['flash'];
    unset($_SESSION['flash']);
    return $data;
}

function is_post(): bool
{
    return $_SERVER['REQUEST_METHOD'] === 'POST';
}

function require_login(): void
{
    if (!isset($_SESSION['user'])) {
        redirect('login.php');
    }
}

function current_user(): ?array
{
    return $_SESSION['user'] ?? null;
}

function format_money($value): string
{
    return 'R$ ' . number_format((float)$value, 2, ',', '.');
}

function format_date(?string $value): string
{
    if (!$value) {
        return '-';
    }
    return date('d/m/Y', strtotime($value));
}
