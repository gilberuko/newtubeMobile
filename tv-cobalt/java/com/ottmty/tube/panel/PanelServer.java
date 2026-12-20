package com.ottmty.tube.panel;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Servidor mínimo solo local (127.0.0.1:8013) para que el menú de YouTube (el script) pueda mostrar la
 * cuenta ligada al panel y cerrar sesión. Solo acepta peticiones que vienen de la página de YouTube.
 * No entrega la contraseña, solo usuario y fecha de vencimiento.
 */
public final class PanelServer {
    public static final int PORT = 8013;
    private static final String ORIGIN = "https://www.youtube.com";

    private static volatile boolean sStarted = false;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private PanelServer() {
    }

    public static synchronized void start(Context context) {
        if (sStarted) return;
        final Context app = context.getApplicationContext();
        final ServerSocket server;
        try {
            server = new ServerSocket(PORT, 8, InetAddress.getByName("127.0.0.1"));
        } catch (IOException e) {
            return; // puerto ocupado: el menú mostrará "no disponible"
        }
        sStarted = true;
        Thread t = new Thread(() -> {
            while (!server.isClosed()) {
                try {
                    final Socket s = server.accept();
                    new Thread(() -> handle(app, s)).start();
                } catch (IOException e) {
                    break;
                }
            }
            sStarted = false;
        }, "panel-local");
        t.setDaemon(true);
        t.start();
    }

    private static void handle(Context app, Socket s) {
        try {
            s.setSoTimeout(5000);
            BufferedReader in = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.UTF_8));
            String line = in.readLine();
            if (line == null) return;
            String[] parts = line.split(" ");
            String method = parts.length > 0 ? parts[0] : "";
            String path = parts.length > 1 ? parts[1] : "";
            int q = path.indexOf('?');
            if (q >= 0) path = path.substring(0, q);
            String origin = "";
            String h;
            while ((h = in.readLine()) != null && !h.isEmpty()) {
                if (h.regionMatches(true, 0, "origin:", 0, 7)) origin = h.substring(7).trim();
            }
            OutputStream out = s.getOutputStream();
            if (!origin.isEmpty() && !origin.equals(ORIGIN)) {
                send(out, 403, "{\"ok\":false}", "");
                return;
            }
            if ("OPTIONS".equals(method)) {
                send(out, 204, "", origin);
            } else if ("GET".equals(method) && "/account".equals(path)) {
                send(out, 200, accountJson(app), origin);
            } else if ("POST".equals(method) && "/logout".equals(path)) {
                send(out, 200, "{\"ok\":true}", origin);
                MAIN.post(() -> PanelGate.userLogout(app));
            } else {
                send(out, 404, "{\"ok\":false}", origin);
            }
        } catch (IOException ignored) {
        } finally {
            try {
                s.close();
            } catch (IOException ignored) {
            }
        }
    }

    private static String accountJson(Context app) {
        if (!PanelSession.isLoggedIn(app)) return "{\"ok\":false}";
        long exp = PanelSession.getExpires(app);
        String date = exp > 0
                ? new SimpleDateFormat("dd/MM/yyyy", Locale.US).format(new Date(exp * 1000L))
                : "";
        return "{\"ok\":true,\"user\":\"" + esc(PanelSession.getUser(app)) + "\",\"expires\":\"" + date + "\"}";
    }

    private static String esc(String v) {
        return v.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    private static void send(OutputStream out, int code, String body, String origin) throws IOException {
        byte[] b = body.getBytes(StandardCharsets.UTF_8);
        StringBuilder sb = new StringBuilder();
        sb.append("HTTP/1.1 ").append(code).append(code == 200 ? " OK" : code == 204 ? " No Content" : " Error").append("\r\n");
        if (!origin.isEmpty()) {
            sb.append("Access-Control-Allow-Origin: ").append(origin).append("\r\n");
            sb.append("Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n");
            sb.append("Access-Control-Allow-Headers: *\r\n");
            sb.append("Access-Control-Allow-Private-Network: true\r\n");
        }
        sb.append("Content-Type: application/json; charset=UTF-8\r\n");
        sb.append("Cache-Control: no-store\r\n");
        sb.append("Content-Length: ").append(b.length).append("\r\n");
        sb.append("Connection: close\r\n\r\n");
        out.write(sb.toString().getBytes(StandardCharsets.UTF_8));
        out.write(b);
        out.flush();
    }
}
