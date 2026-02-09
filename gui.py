import pygame
import chess
import threading
import math

# --- KONFIGURACJA ---
WIDTH, HEIGHT = 600, 600
DIMENSION = 8
SQ_SIZE = HEIGHT // DIMENSION
IMAGES = {}

def load_images():
    pieces = ['wp', 'wr', 'wn', 'wb', 'wk', 'wq', 'bp', 'br', 'bn', 'bb', 'bk', 'bq']
    for piece in pieces:
        IMAGES[piece] = pygame.transform.scale(
            pygame.image.load(f"figury/{piece}.svg"), (SQ_SIZE, SQ_SIZE)
        )

def draw_board(screen):
    colors = [pygame.Color("white"), pygame.Color("gray")]
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            color = colors[((r + c) % 2)]
            pygame.draw.rect(screen, color, pygame.Rect(c*SQ_SIZE, r*SQ_SIZE, SQ_SIZE, SQ_SIZE))

def draw_arrow(screen, start_sq, end_sq, color=(0, 255, 0, 150)):
    def get_center(sq):
        c = chess.square_file(sq)
        r = 7 - chess.square_rank(sq)
        return (c * SQ_SIZE + SQ_SIZE // 2, r * SQ_SIZE + SQ_SIZE // 2)

    start_pos = get_center(start_sq)
    end_pos = get_center(end_sq)
    
    surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.line(surface, color, start_pos, end_pos, 10)
    
    angle = math.atan2(start_pos[1] - end_pos[1], start_pos[0] - end_pos[0])
    arrow_size = 20
    p1 = (end_pos[0] + arrow_size * math.cos(angle + math.pi/6), 
          end_pos[1] + arrow_size * math.sin(angle + math.pi/6))
    p2 = (end_pos[0] + arrow_size * math.cos(angle - math.pi/6), 
          end_pos[1] + arrow_size * math.sin(angle - math.pi/6))
    pygame.draw.polygon(surface, color, [end_pos, p1, p2])
    screen.blit(surface, (0, 0))

def highlight_squares(screen, selected_sq, possible_moves, premove):
    # Podświetlenie premove (na czerwono)
    if premove:
        for sq in [premove.from_square, premove.to_square]:
            s = pygame.Surface((SQ_SIZE, SQ_SIZE))
            s.set_alpha(150)
            s.fill(pygame.Color("red"))
            screen.blit(s, (chess.square_file(sq) * SQ_SIZE, (7 - chess.square_rank(sq)) * SQ_SIZE))

    # Podświetlenie wybranego pola (na żółto)
    if selected_sq:
        r, c = selected_sq
        s = pygame.Surface((SQ_SIZE, SQ_SIZE))
        s.set_alpha(100)
        s.fill(pygame.Color("yellow"))
        screen.blit(s, (c * SQ_SIZE, r * SQ_SIZE))
        
        for move_sq in possible_moves:
            m_col = chess.square_file(move_sq)
            m_row = 7 - chess.square_rank(move_sq)
            pygame.draw.circle(screen, (0, 255, 0, 150),
                (m_col * SQ_SIZE + SQ_SIZE // 2, m_row * SQ_SIZE + SQ_SIZE // 2), SQ_SIZE // 6)

def draw_pieces(screen, board, drag_info=None):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            sq = chess.square(c, 7-r)
            if drag_info and sq == drag_info['start_sq']:
                continue
            piece = board.piece_at(sq)
            if piece:
                symbol = piece.symbol()
                key = ('w' if symbol.isupper() else 'b') + symbol.lower()
                screen.blit(IMAGES[key], pygame.Rect(c*SQ_SIZE, r*SQ_SIZE, SQ_SIZE, SQ_SIZE))

def draw_promotion_menu(screen, turn):
    color_char = 'w' if turn == chess.WHITE else 'b'
    options = ['q', 'r', 'b', 'n']
    menu_rect = pygame.Rect(WIDTH//4, HEIGHT//3, WIDTH//2, SQ_SIZE)
    pygame.draw.rect(screen, pygame.Color("lightgray"), menu_rect)
    pygame.draw.rect(screen, pygame.Color("black"), menu_rect, 3)
    
    for i, opt in enumerate(options):
        img = IMAGES[color_char + opt]
        screen.blit(img, (WIDTH//4 + i * SQ_SIZE, HEIGHT//3))

def send_move_async(client, game_id, move_uci):
    def run():
        try:
            client.bots.make_move(game_id, move_uci)
        except Exception as e:
            print(f"Błąd sieci: {e}")
    threading.Thread(target=run, daemon=True).start()

def draw_game_over(screen, text):
    font = pygame.font.SysFont("Arial", 48, bold=True)
    text_surface = font.render(text, True, pygame.Color("red"))
    text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(128)
    overlay.fill((0, 0, 0))
    screen.blit(overlay, (0, 0))
    screen.blit(text_surface, text_rect)

def main(my_chess_board, client, game_id):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Lichess Bot - Premove & Arrows")
    load_images()
    
    game = my_chess_board
    my_color = chess.WHITE 
    running = True
    
    dragging = False
    drag_info = {'piece': None, 'start_sq': None, 'pos': (0, 0)}
    selected_sq = None 
    possible_moves = []
    arrows = []
    right_click_start = None
    premove = None

    is_promoting = False
    promotion_move_data = None

    while running:
        # Obsługa Premove
        if game.board.turn == my_color and premove:
            if premove in game.board.legal_moves:
                game.board.push(premove)
                send_move_async(client, game_id, premove.uci())
            premove = None

        game_over_text = game.get_status_text()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                try:
                    client.bots.resign_game(game_id)
                    print("Partia poddana. Zamykanie...")
                except Exception as ex:
                    print(f"Nie udało się poddać partii: {ex}")

                running = False
            
            elif e.type == pygame.MOUSEBUTTONDOWN:
                location = pygame.mouse.get_pos()
                col, row = location[0] // SQ_SIZE, location[1] // SQ_SIZE
                chess_sq = chess.square(col, 7 - row)

                if is_promoting:
                    # Logika kliknięcia w menu promocji
                    if HEIGHT//3 <= location[1] <= HEIGHT//3 + SQ_SIZE:
                        menu_x_start = WIDTH//4
                        if menu_x_start <= location[0] <= menu_x_start + 4*SQ_SIZE:
                            idx = (location[0] - menu_x_start) // SQ_SIZE
                            pieces = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
                            move = chess.Move(promotion_move_data[0], promotion_move_data[1], promotion=pieces[idx])
                            
                            game.board.push(move)
                            send_move_async(client, game_id, move.uci())
                            is_promoting = False
                    continue

                if e.button == 3:
                    if premove:
                        premove = None # Anulowanie premove
                        print("Premove anulowany.")
                    else:
                        right_click_start = chess_sq
                elif e.button == 1: # Lewy przycisk - drag
                    arrows = [] 
                    piece = game.board.piece_at(chess_sq)
                    if piece:
                        dragging = True
                        drag_info = {'piece': piece, 'start_sq': chess_sq, 'pos': location}
                        selected_sq = (row, col)
                        possible_moves = [m.to_square for m in game.board.legal_moves if m.from_square == chess_sq]

            elif e.type == pygame.MOUSEMOTION:
                if dragging:
                    drag_info['pos'] = e.pos

            elif e.type == pygame.MOUSEBUTTONUP:
                location = pygame.mouse.get_pos()
                col, row = location[0] // SQ_SIZE, location[1] // SQ_SIZE
                chess_sq = chess.square(col, 7 - row)

                if e.button == 3: # Koniec strzałki
                    if right_click_start is not None and right_click_start != chess_sq:
                        arrows.append((right_click_start, chess_sq))
                    right_click_start = None
                
                elif e.button == 1 and dragging:
                    move = chess.Move(drag_info['start_sq'], chess_sq)
                    
                    # Sprawdzenie czy to ruch z promocją 
                    piece = drag_info['piece']
                    if piece.piece_type == chess.PAWN and chess.square_rank(chess_sq) in [0, 7]:
                        temp_move = chess.Move(drag_info['start_sq'], chess_sq, promotion=chess.QUEEN)
                        if temp_move in game.board.legal_moves:
                            is_promoting = True
                            promotion_move_data = (drag_info['start_sq'], chess_sq)
                    
                    elif game.board.turn == my_color:
                        if move in game.board.legal_moves:
                            game.board.push(move)
                            send_move_async(client, game_id, move.uci())
                    else:
                        premove = move
                    
                    dragging = False
                    selected_sq = None
                    possible_moves = []

        # --- RYSOWANIE ---
        draw_board(screen)
        highlight_squares(screen, selected_sq, possible_moves, premove)
        draw_pieces(screen, game.board, drag_info if dragging else None)
        
        for start, end in arrows:
            draw_arrow(screen, start, end)

        if dragging:
            symbol = drag_info['piece'].symbol()
            key = ('w' if symbol.isupper() else 'b') + symbol.lower()
            screen.blit(IMAGES[key], (drag_info['pos'][0] - SQ_SIZE//2, drag_info['pos'][1] - SQ_SIZE//2))

        if game_over_text:
            draw_game_over(screen, game_over_text)

        if is_promoting:
            draw_promotion_menu(screen, game.board.turn)

        pygame.display.flip()

    pygame.quit()