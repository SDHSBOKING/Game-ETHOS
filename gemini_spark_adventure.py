import pygame
import os

# --- 1. KONSTANTA GLOBAL ---
# Pengaturan Layar
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 32  # Ukuran ubin/blok dalam piksel (32x32 disarankan untuk pixel art)

# Warna
COLOR_SKY_BLUE = (135, 206, 235)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_YELLOW = (255, 255, 0)
COLOR_RED = (255, 0, 0)

# Pengaturan Game Fisika
FPS = 60
PLAYER_JUMP_STRENGTH = -10  # Kekuatan lompat Sparky
GRAVITY = 0.5               # Kekuatan gravitasi
MAX_FALL_SPEED = 7          # Batas kecepatan jatuh Sparky
PLAYER_SPEED = 3            # Kecepatan bergerak horizontal Sparky
ENEMY_SPEED = 1             # Kecepatan bergerak horizontal musuh

# Jalur Aset
# Menggunakan os.path.join untuk kompatibilitas sistem operasi
BASE_DIR = os.path.dirname(__file__)
ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
IMAGES_DIR = os.path.join(ASSETS_DIR, 'images')

# --- 2. INISIALISASI PYGAME ---
pygame.init()
SCREEN = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Gemini Spark Adventure")
CLOCK = pygame.time.Clock()

# --- 3. MEMUAT ASET GAMBAR ---
def load_image(filename, scale=TILE_SIZE):
    """
    Memuat gambar dari direktori aset dan mengubah ukurannya.
    Mengembalikan objek Surface Pygame.
    """
    path = os.path.join(IMAGES_DIR, filename)
    try:
        image = pygame.image.load(path).convert_alpha()
        if scale:
            image = pygame.transform.scale(image, (scale, scale))
        return image
    except pygame.error as e:
        print(f"Error: Tidak dapat memuat gambar {path}. Pastikan file ada di 'assets/images/'.")
        print(e)
        pygame.quit()
        exit()

# Memuat semua gambar yang diperlukan
SPARKY_IMG = load_image('sparky.png')
GROUND_IMG = load_image('ground.png')
QUESTION_BLOCK_IMG = load_image('question_block.png')
EMPTY_BLOCK_IMG = load_image('empty_block.png') # Buat gambar blok kosong atau gunakan ground_img
ENEMY_IMG = load_image('enemy.png')

# Jika Anda tidak memiliki empty_block.png, Anda bisa menggunakan ground_img sebagai pengganti
if EMPTY_BLOCK_IMG is None: # Periksa jika load_image gagal
    EMPTY_BLOCK_IMG = GROUND_IMG

# --- 4. DEFINISI KELAS GAME OBJEK ---

class Sparky(pygame.sprite.Sprite):
    """
    Merepresentasikan karakter pemain Sparky.
    Menangani pergerakan, lompatan, gravitasi, dan tabrakan dasar.
    """
    def __init__(self, x, y):
        super().__init__()
        self.image = SPARKY_IMG
        self.rect = self.image.get_rect(topleft=(x, y))
        self.vel_y = 0
        self.vel_x = 0
        self.is_jumping = False
        self.in_air = True # Default, dianggap di udara sampai tabrakan pertama dengan tanah

    def update(self, world_tiles):
        """Memperbarui status Sparky setiap frame."""
        dx = self.vel_x
        dy = self.vel_y

        # Terapkan gravitasi
        if self.in_air:
            self.vel_y += GRAVITY
            if self.vel_y > MAX_FALL_SPEED:
                self.vel_y = MAX_FALL_SPEED
        dy += self.vel_y

        # Deteksi tabrakan horizontal
        for tile in world_tiles:
            # Perhatikan: tile di world_tiles adalah tuple (tile_obj, tile_rect)
            if tile[1].colliderect(self.rect.x + dx, self.rect.y, self.rect.width, self.rect.height):
                dx = 0 # Hentikan pergerakan horizontal jika menabrak

        # Deteksi tabrakan vertikal
        on_ground = False
        for tile in world_tiles:
            if tile[1].colliderect(self.rect.x, self.rect.y + dy, self.rect.width, self.rect.height):
                # Jatuh ke tanah
                if self.vel_y > 0:
                    dy = tile[1].top - self.rect.bottom
                    self.vel_y = 0
                    self.in_air = False
                    self.is_jumping = False
                    on_ground = True
                # Menabrak blok dari bawah saat melompat
                elif self.vel_y < 0:
                    dy = tile[1].bottom - self.rect.top
                    self.vel_y = 0
                    # Panggil metode hit jika itu Question Block
                    if isinstance(tile[0], Tile) and tile[0].type == 'question_block':
                        tile[0].hit()
        
        # Jika tidak ada tabrakan vertikal dan tidak di tanah, berarti masih di udara
        if not on_ground and not self.is_jumping: # Hanya set is_in_air jika tidak sedang di tanah atau baru selesai lompat
            self.in_air = True


        # Perbarui posisi pemain
        self.rect.x += dx
        self.rect.y += dy

        # Batasi agar tidak jatuh dari layar (Game Over sederhana)
        if self.rect.y > SCREEN_HEIGHT + TILE_SIZE: # Jatuh sedikit di bawah layar
            print("Game Over! Sparky jatuh.")
            # Di game sungguhan, ini akan memicu reset level atau kehilangan nyawa
            pygame.quit()
            exit()

    def jump(self):
        """Sparky mencoba melompat."""
        if not self.is_jumping and not self.in_air:
            self.vel_y = PLAYER_JUMP_STRENGTH
            self.is_jumping = True
            self.in_air = True # Masuk mode udara segera setelah melompat

    def move(self, direction):
        """Mengatur kecepatan horizontal Sparky."""
        if direction == "left":
            self.vel_x = -PLAYER_SPEED
        elif direction == "right":
            self.vel_x = PLAYER_SPEED
        elif direction == "stop":
            self.vel_x = 0

    def draw(self, screen):
        """Menggambar Sparky di layar."""
        screen.blit(self.image, self.rect)


class Tile(pygame.sprite.Sprite):
    """
    Merepresentasikan blok atau ubin di dunia game.
    """
    def __init__(self, x, y, image, tile_type='ground'):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(topleft=(x, y))
        self.type = tile_type
        self.hit_count = 0 # Untuk question block, bisa digunakan untuk item muncul sekali

    def hit(self):
        """Logika saat blok ini dipukul dari bawah."""
        if self.type == 'question_block':
            if self.hit_count == 0:
                print("Question Block Hit! (Koin atau Power-up muncul di sini)")
                # TODO: Tambahkan logika untuk mengeluarkan koin/power-up di sini
                self.image = EMPTY_BLOCK_IMG  # Ubah ke gambar blok kosong setelah dipukul
                self.hit_count += 1


class Enemy(pygame.sprite.Sprite):
    """
    Merepresentasikan musuh sederhana yang bergerak bolak-balik.
    """
    def __init__(self, x, y):
        super().__init__()
        self.image = ENEMY_IMG
        self.rect = self.image.get_rect(topleft=(x, y))
        self.direction = 1 # 1 untuk kanan, -1 untuk kiri
        self.speed = ENEMY_SPEED

    def update(self, world_tiles):
        """Memperbarui posisi musuh dan deteksi tepi."""
        self.rect.x += self.direction * self.speed

        # Deteksi tepi platform (sederhana: jika akan jatuh, balik arah)
        # Akan lebih baik jika ada deteksi tepi platform yang lebih canggih
        # Misalnya, melihat apakah ada tile di bawah di posisi berikutnya
        next_pos_x = self.rect.x + self.direction * self.speed * TILE_SIZE # Coba lihat satu tile ke depan
        
        # Periksa apakah ada tanah di bawah posisi berikutnya musuh
        # Ini adalah logika yang sangat sederhana dan bisa disempurnakan
        # Lebih baik: gunakan raycasting ke bawah atau cek tile di bawah kaki musuh
        hit_edge = True
        for tile_obj, tile_rect in world_tiles:
            if tile_rect.collidepoint(next_pos_x + TILE_SIZE / 2, self.rect.bottom + 5): # Cek sedikit di bawah kaki
                hit_edge = False
                break
        
        # Atau, jika menabrak dinding
        for tile_obj, tile_rect in world_tiles:
            if tile_rect.colliderect(self.rect.x + self.direction * self.speed, self.rect.y, self.rect.width, self.rect.height):
                self.direction *= -1 # Balik arah jika menabrak blok horizontal
                break

        if hit_edge:
             self.direction *= -1 # Balik arah jika tidak ada tanah di depan

    def draw(self, screen):
        """Menggambar musuh di layar."""
        screen.blit(self.image, self.rect)


class World:
    """
    Membangun dunia game dari data peta 2D.
    """
    def __init__(self, data):
        self.tile_list = []
        self.enemies = pygame.sprite.Group() # Group untuk musuh

        row_count = 0
        for row in data:
            col_count = 0
            for tile_value in row:
                x = col_count * TILE_SIZE
                y = row_count * TILE_SIZE

                if tile_value == 1: # Ground
                    tile_obj = Tile(x, y, GROUND_IMG, 'ground')
                    self.tile_list.append((tile_obj, tile_obj.rect))
                elif tile_value == 2: # Question Block
                    tile_obj = Tile(x, y, QUESTION_BLOCK_IMG, 'question_block')
                    self.tile_list.append((tile_obj, tile_obj.rect))
                elif tile_value == 3: # Enemy
                    enemy_obj = Enemy(x, y)
                    self.enemies.add(enemy_obj)
                # Tambahkan jenis tile lain di sini
                col_count += 1
            row_count += 1

    def draw(self, screen):
        """Menggambar semua tile di dunia."""
        for tile_obj, tile_rect in self.tile_list:
            screen.blit(tile_obj.image, tile_rect)
        self.enemies.draw(screen) # Gambar semua musuh di group

    def update(self):
        """Memperbarui semua objek di dunia (misal: musuh)."""
        self.enemies.update(self.tile_list) # Meneruskan tile_list untuk deteksi tabrakan musuh

# --- 5. DATA LEVEL ---
# 0: Kosong
# 1: Blok Tanah
# 2: Blok Tanda Tanya
# 3: Musuh (dummy)
# Level ini berukuran 25 kolom x 25 baris (SCREEN_WIDTH/TILE_SIZE x SCREEN_HEIGHT/TILE_SIZE)
level_data = [
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    # Baris ini dekat bagian bawah layar
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1] # Baris paling bawah adalah tanah
]

# Tambahkan beberapa elemen ke level untuk pengujian
level_data[21][3] = 1 # Platform
level_data[21][4] = 1
level_data[21][5] = 1
level_data[19][8] = 1 # Platform
level_data[19][9] = 2 # Question Block
level_data[19][10] = 1
level_data[17][13] = 1 # Platform
level_data[17][14] = 1
level_data[17][15] = 2 # Question Block
level_data[24][18] = 3 # Musuh di atas tanah
level_data[24][6] = 3 # Musuh di atas tanah

# --- 6. INISIALISASI OBJEK GAME ---
sparky = Sparky(100, SCREEN_HEIGHT - TILE_SIZE * 3) # Posisi awal Sparky (di atas tanah)
world = World(level_data)

# --- 7. LOOP UTAMA GAME ---
running = True
while running:
    # --- Penanganan Event ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                sparky.move("left")
            if event.key == pygame.K_RIGHT:
                sparky.move("right")
            if event.key == pygame.K_SPACE:
                sparky.jump()
        if event.type == pygame.KEYUP:
            # Hentikan gerakan horizontal hanya jika tombol yang dilepas sesuai dengan arah saat ini
            if event.key == pygame.K_LEFT and sparky.vel_x < 0:
                sparky.move("stop")
            if event.key == pygame.K_RIGHT and sparky.vel_x > 0:
                sparky.move("stop")

    # --- Perbarui Game State ---
    # Update Sparky (pasa tile_list dunia untuk deteksi tabrakan)
    sparky.update(world.tile_list)
    # Update Musuh
    world.update()

    # Deteksi tabrakan Sparky dengan Musuh (Sederhana: sentuh = kalah)
    for enemy in world.enemies:
        if sparky.rect.colliderect(enemy.rect):
            # Logika tabrakan Sparky vs Musuh
            # Contoh: jika Sparky melompat di atas musuh, musuh kalah
            if sparky.vel_y > 0 and sparky.rect.bottom <= enemy.rect.centery: # Sparky jatuh & di atas musuh
                print("Musuh terkalahkan!")
                enemy.kill() # Hapus musuh dari group
                sparky.vel_y = PLAYER_JUMP_STRENGTH * 0.5 # Pantulan kecil
            else:
                print("Sparky terkena musuh! Game Over!")
                # Di sini bisa dikurangi HP, atau langsung Game Over
                running = False # Untuk demo, langsung keluar

    # --- Gambar ke Layar ---
    SCREEN.fill(COLOR_SKY_BLUE)  # Latar belakang biru langit

    world.draw(SCREEN)  # Gambar dunia (blok dan musuh)
    sparky.draw(SCREEN) # Gambar Sparky

    pygame.display.flip()  # Update seluruh layar
    CLOCK.tick(FPS)        # Batasi FPS

# --- 8. KELUAR DARI PYGAME ---
pygame.quit()