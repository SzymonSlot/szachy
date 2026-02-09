import chess

class ChessBoard:
    def __init__(self):
        # Inicjalizacja nowej partii
        self.board = chess.Board()

    def display(self):
        # Wyświetla planszę w konsoli
        print("\n")
        print(self.board)
        print("\n")

    # Funkcja dla gry lokalnej 
    def make_move(self, move_san):
        """
        Przyjmuje ruch w notacji SAN
        """
        try:
            self.board.push_san(move_san)
            print(f"Wykonano ruch: {move_san}")
            return True
        except ValueError:
            print(f"Nielegalny ruch: {move_san}")
            return False
    
    # Funkcja do gry z botem
    def make_move_uci(self, uci_move):
        move = chess.Move.from_uci(uci_move)
        if move in self.board.legal_moves:
            self.board.push(move)
            return True
        return False

    def get_status(self):
        if self.board.is_checkmate():
            return "Mat!"
        if self.board.is_stalemate():
            return "Pat!"
        return "Gra trwa..."
    
    def get_legal_moves_for_piece(self, square):
        """Zwraca listę pól, na które może ruszyć się figura z danego pola."""
        moves = []
        for move in self.board.legal_moves:
            if move.from_square == square:
                moves.append(move.to_square)
        return moves
    
    def update_from_fen(self, fen):
        self.board.set_fen(fen)
    
    def get_status_text(self):
        if self.board.is_checkmate():
            return "MAT! Koniec gry."
        if self.board.is_stalemate():
            return "PAT! Remis."
        if self.board.is_insufficient_material():
            return "REMIS! Brak materiału."
        if self.board.is_game_over():
            return f"KONIEC GRY! Wynik: {self.board.result()}"
        return None

# Szybki test
if __name__ == "__main__":
    my_board = ChessBoard()
    my_board.display()
    
    # Przykładowe ruchy
    my_board.make_move("e4")
    my_board.make_move("e5")
    my_board.display()
    print(my_board.get_status())