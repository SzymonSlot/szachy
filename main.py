import berserk
import threading
import os
import chess
from dotenv import load_dotenv
from board import ChessBoard
from gui import main as start_gui

# Ładowanie tokenu dostępu do bota Lichess z .env 
load_dotenv()
token = os.getenv('lichessToken')
session = berserk.TokenSession(token)
client = berserk.Client(session=session)

# Funkcja pobiera ruchy z serwera i aktualizuje planszę
def game_listener(game_id, my_chess_board):
    for event in client.bots.stream_game_state(game_id):
        if event['type'] in ['gameFull', 'gameState']:
            state = event['state'] if event['type'] == 'gameFull' else event
            moves_list = state['moves'].split()
            
            local_move_count = len(my_chess_board.board.move_stack)
            server_move_count = len(moves_list)

            if server_move_count > local_move_count:
                missing_moves = moves_list[local_move_count:]
                
                for move_uci in missing_moves:
                    move = chess.Move.from_uci(move_uci)
                    if move in my_chess_board.board.legal_moves:
                        my_chess_board.board.push(move)
                    else:
                        new_board = chess.Board()
                        for m in moves_list:
                            new_board.push_uci(m)
                        my_chess_board.board = new_board
                        break

if __name__ == "__main__":
    my_board = ChessBoard()
    
    # Początek gry
    challenge = client.challenges.create_ai(level=1, color="white")
    game_id = challenge['id']

    # URUCHAMIAMY NASŁUCHIWANIE W TLE
    threading.Thread(target=game_listener, args=(game_id, my_board), daemon=True).start()

    # URUCHAMIAMY GUI
    start_gui(my_board, client, game_id)