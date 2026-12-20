package com.ottmty.tube.panel;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;

/**
 * Arranca el servidor local en cuanto inicia el proceso de la app (antes de que YouTube pida su
 * script), aunque se abra desde "recientes" sin pasar por la pantalla de inicio de sesión.
 */
public class PanelInitProvider extends ContentProvider {
    @Override
    public boolean onCreate() {
        if (getContext() != null) PanelServer.start(getContext());
        return true;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] selectionArgs, String sortOrder) {
        return null;
    }

    @Override
    public String getType(Uri uri) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] selectionArgs) {
        return 0;
    }
}
