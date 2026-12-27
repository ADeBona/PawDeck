package deck.pawdeck;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.io.IOException;

/** Read-only Litematica indicators. No sockets, commands, account or world data. */
public final class PawDeckClient implements ClientModInitializer {
    @Override public void onInitializeClient() {
        FabricLoader loader = FabricLoader.getInstance();
        if (!loader.isModLoaded("litematica") || !loader.isModLoaded("malilib")) return;
        Path config = loader.getGameDir().resolve("config");
        Thread t = new Thread(() -> watch(config), "PawDeck indicators");
        t.setDaemon(true);
        t.start();
    }

    static void watch(Path dir) {
        long pid = ProcessHandle.current().pid();
        Path target = dir.resolve("pawdeck-" + pid + ".json");
        try {
            Thread.sleep(3500);
            Class<?> type = Class.forName("fi.dy.masa.litematica.config.Configs$Generic");
            Object easy = type.getField("EASY_PLACE_MODE").get(null);
            Object pick = type.getField("PICK_BLOCK_ENABLED").get(null);
            Method value = easy.getClass().getMethod("getBooleanValue");
            Files.createDirectories(dir);
            Runtime.getRuntime().addShutdownHook(new Thread(() -> {
                try { Files.deleteIfExists(target); } catch (IOException ignored) {}
            }));
            String last = null;
            while (!Thread.currentThread().isInterrupted()) {
                boolean e = (boolean)value.invoke(easy);
                boolean p = (boolean)value.invoke(pick);
                String state = "{\"easy\":" + e + ",\"pick\":" + p + "}";
                if (!state.equals(last)) {
                    Path temp = Files.createTempFile(dir,"pawdeck-", ".tmp");
                    try {
                        Files.writeString(temp, state);
                        Files.move(temp,target,StandardCopyOption.REPLACE_EXISTING);
                        last = state;
                    } catch (IOException busy) {
                        Thread.sleep(500);
                    } finally {
                        Files.deleteIfExists(temp);
                    }
                }
                Thread.sleep(250);
            }
        } catch (InterruptedException stopped) {
            Thread.currentThread().interrupt();
        } catch (ReflectiveOperationException | LinkageError | RuntimeException | IOException error) {
            try { Files.deleteIfExists(target); } catch (IOException ignored) {}
            System.err.println("[PawDeck] Telemetry unavailable: " + error.getClass().getSimpleName());
        }
    }
}
