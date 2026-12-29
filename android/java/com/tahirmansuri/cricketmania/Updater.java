package com.tahirmansuri.cricketmania;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * Keeps the game inside the app as new as the one on the website, without a new app from the store.
 * The website lists the files of its newest version in app/list.txt (made by app/bundle.py): a rising number, and the size and SHA-256
 * of every file. Files that are packed in the app, or were fetched before, are not fetched again. A version is used only when it is complete
 * and every file matches its SHA-256; until then, and without internet, the game stays as it is. A version that fails to open three times
 * is never used again. Only what runs in the web view is replaced, never code of the app itself.
 */
class Updater {
  /** What this app can offer to the game. A version that needs more is left alone until the app itself is updated. */
  static final int SHELL = 1;
  private static final int TRIES = 3, MOST = 60 << 20;

  /** Files packed in the app. */
  interface Packed { InputStream open(String path) throws IOException; }

  static class Item { String path, url, sha; int size; }

  static class Version {
    int n, shell;
    final Map<String, Item> files = new HashMap<String, Item>();
    /** First line: number and shell. Then one file a line: sha size path address. */
    static Version read(String text) throws IOException {
      try {
        Version v = new Version();
        String[] rows = text.trim().split("\n"), top = rows[0].trim().split(" ");
        v.n = Integer.parseInt(top[0]);
        v.shell = Integer.parseInt(top[1]);
        long all = 0;
        for (int i = 1; i < rows.length; i++) {
          String[] c = rows[i].trim().split(" ");
          Item f = new Item();
          f.sha = c[0]; f.size = Integer.parseInt(c[1]); f.path = c[2]; f.url = c[3];
          if (!f.sha.matches("[0-9a-f]{64}") || f.size < 0 || !safe(f.path) || !safe(f.url)) throw new IOException("bad row");
          all += f.size;
          v.files.put(f.path, f);
        }
        if (v.n < 1 || all > MOST || !v.files.containsKey("index.html")) throw new IOException("bad list");
        return v;
      } catch (RuntimeException e) { throw new IOException("bad list"); }
    }
    private static boolean safe(String p) { return p.matches("[A-Za-z0-9_][A-Za-z0-9_./-]*") && !p.contains("..") && !p.contains("//"); }
  }

  private final File dir;
  private final Packed packed;
  private final String[] sites;
  private final Version own;
  private final Map<String, String> ownSha = new HashMap<String, String>();
  private Version now;

  Updater(File dir, Packed packed, String... sites) throws IOException {
    this.dir = dir; this.packed = packed; this.sites = sites;
    own = Version.read(text(packed.open("list.txt")));
    for (Item f : own.files.values()) ownSha.put(f.sha, f.path);
    now = own;
    dir.mkdirs();
  }

  int number() { return now.n; }

  /** The page is about to be opened: decide which version it gets. */
  synchronized void begin() {
    now = own;
    try {
      File next = new File(dir, "next"), cur = new File(dir, "current");
      if (next.exists()) next.renameTo(cur);
      if (!cur.exists()) return;
      Version v = Version.read(text(new FileInputStream(cur)));
      if (v.n <= own.n || v.n == bad() || v.shell > SHELL || !complete(v)) { clear(); return; }
      String[] t = note("tries").split(" ");
      int tries = t.length == 2 && t[0].equals("" + v.n) ? Integer.parseInt(t[1]) : 0;
      if (tries >= TRIES) { write("bad", "" + v.n); clear(); return; }
      write("tries", v.n + " " + (tries + 1));
      now = v;
    } catch (Exception e) { now = own; }
  }

  /** Only the packed game is left, and the note about a version that did not open. */
  private void clear() {
    String[] all = dir.list();
    if (all != null) for (String a : all) if (!a.equals("bad")) new File(dir, a).delete();
  }

  /** The game has opened properly. */
  synchronized void opened() { new File(dir, "tries").delete(); }

  /** A file of the version in use. */
  InputStream open(String path) throws IOException {
    Item f;
    synchronized (this) { f = now.files.get(path); }
    if (f == null) throw new IOException(path);
    String p = ownSha.get(f.sha);
    return p != null ? packed.open(p) : new FileInputStream(new File(dir, f.sha));
  }

  /** Asks the website and fetches what is new. True when a newer version is ready for the next start. Not for the main thread. */
  boolean check() {
    for (String s : sites) try { return check(s); } catch (Exception e) { /* this address does not work: the next one */ }
    return false;
  }

  private boolean check(String site) throws Exception {
    Version v = Version.read(new String(fetch(site + "app/list.txt", 1 << 18), "UTF-8"));
    if (v.shell > SHELL || v.n <= now.n || v.n == bad()) return false;
    File next = new File(dir, "next");
    if (next.exists()) {
      Version w = Version.read(text(new FileInputStream(next)));
      if (w.n == v.n && complete(w)) return true;
    }
    for (Item f : v.files.values()) {
      if (has(f)) continue;
      if (dir.getUsableSpace() < f.size * 3L) return false;
      byte[] b = fetch(site + f.url, f.size);
      if (b.length != f.size || !sha(b).equals(f.sha)) throw new IOException("changed");   // the website is just being changed
      save(new File(dir, f.sha), b);
    }
    synchronized (this) {
      StringBuilder s = new StringBuilder(v.n + " " + v.shell);
      for (Item f : v.files.values()) s.append('\n').append(f.sha).append(' ').append(f.size).append(' ').append(f.path).append(' ').append(f.url);
      write("next", s.toString());
      Set<String> keep = new HashSet<String>();
      for (Item f : v.files.values()) keep.add(f.sha);
      for (Item f : now.files.values()) keep.add(f.sha);
      String[] all = dir.list();
      if (all != null) for (String a : all) if (a.length() == 64 && !keep.contains(a)) new File(dir, a).delete();
    }
    return true;
  }

  private boolean has(Item f) { return ownSha.containsKey(f.sha) || new File(dir, f.sha).length() == f.size && new File(dir, f.sha).exists(); }
  private boolean complete(Version v) { for (Item f : v.files.values()) if (!has(f)) return false; return true; }
  private int bad() { try { return Integer.parseInt(note("bad")); } catch (NumberFormatException e) { return -1; } }
  private String note(String name) { try { return text(new FileInputStream(new File(dir, name))).trim(); } catch (IOException e) { return ""; } }
  private void write(String name, String s) throws IOException { save(new File(dir, name), s.getBytes("UTF-8")); }

  /** Written beside it first and then renamed, so that a half written file is never used. */
  private void save(File f, byte[] b) throws IOException {
    File t = new File(dir, "part");
    FileOutputStream o = new FileOutputStream(t);
    try { o.write(b); o.getFD().sync(); } finally { o.close(); }
    if (!t.renameTo(f)) throw new IOException("rename");
  }

  private byte[] fetch(String url, int most) throws IOException {
    HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
    try {
      c.setConnectTimeout(10000);
      c.setReadTimeout(20000);
      c.setUseCaches(false);
      if (c.getResponseCode() != 200) throw new IOException("" + c.getResponseCode());
      return bytes(c.getInputStream(), most);
    } finally { c.disconnect(); }
  }

  private static byte[] bytes(InputStream in, int most) throws IOException {
    try {
      ByteArrayOutputStream o = new ByteArrayOutputStream();
      byte[] b = new byte[1 << 15];
      for (int k; (k = in.read(b)) > 0; ) { o.write(b, 0, k); if (o.size() > most) throw new IOException("too long"); }
      return o.toByteArray();
    } finally { in.close(); }
  }
  private static String text(InputStream in) throws IOException { return new String(bytes(in, 1 << 18), "UTF-8"); }

  private static String sha(byte[] b) throws Exception {
    StringBuilder s = new StringBuilder();
    for (byte x : MessageDigest.getInstance("SHA-256").digest(b)) s.append(String.format("%02x", x));
    return s.toString();
  }
}
