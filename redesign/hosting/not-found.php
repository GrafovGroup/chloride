<?php
// LiteSpeed resets the original rewrite context for an ErrorDocument.
// Only the two fixed local HTML files can be served by this handler.
http_response_code(404);
header('Content-Type: text/html; charset=UTF-8');
header('Cache-Control: no-store');
$path = $_SERVER['REDIRECT_URL'] ?? $_SERVER['REQUEST_URI'] ?? '/';
$french = preg_match('~^/fr(?:/|[?]|$)~', $path);
readfile(__DIR__ . ($french ? '/fr/404.html' : '/404.html'));
