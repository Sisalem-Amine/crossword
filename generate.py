import sys

from crossword import *


class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy()
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            letters[i][j], fill="black", font=font
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """

        # Loop throught each variable
        for var in self.domains:
            remove_words = []

            # Loop through each word in variable domain
            for word in self.domains[var]:

                # Compare word length with the variable length
                if len(word) != var.length:

                    # Add word to the list of words to remove
                    remove_words.append(word)

            # Loop through words to remove
            for w in remove_words:
                self.domains[var].remove(w)

                    

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        
        revised = False
    
        # Get the overlap beteween x and y
        overlap = self.crossword.overlaps[x, y]

        # Check if there is an overlap
        if not overlap:
            return False
        
        (i, j) = overlap
        remove_words = []
        
        # Loop through all words in x domain:
        for x_word in self.domains[x]:
            has_support = False

            # Loop through all words in y domain:
            for y_word in self.domains[y]:

                # Check for the overlap
                if x_word[i] == y_word[j]:
                    has_support = True
                    break

            # Check if x_word must be removed
            if not has_support:
                remove_words.append(x_word)
                revised = True

        # Remove words from x domain
        for word in remove_words:
            self.domains[x].remove(word)

        return revised

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.
        """
        
        # initialize queue of arcs
        if arcs is None:
            queue = []
            for x in self.domains:
                for y in self.crossword.neighbors(x):
                    queue.append((x, y))
        else:
            queue = list(arcs)

        # process arcs until queue is empty
        while queue:
            (x, y) = queue.pop(0)
            if self.revise(x, y):
                # fail if a domain is emptied
                if len(self.domains[x]) == 0:
                    return False
                # re-add neighboring arcs if domain changed
                for z in self.crossword.neighbors(x) - {y}:
                    queue.append((z, x))

        return True

    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        
        # Loop through each variable 
        for var in self.domains:
            
            # Check if var has a value assigned
            if not var in assignment:
                return False

        return True

    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        
        # Loop through each var and its word
        for var, word  in assignment.items():

            # Check if word length is same as var length
            if len(word) != var.length:
                return False

            # Check if there is no duplicates
            if len(set(assignment.values())) != len(assignment):
                return False

        # Check for overlaps
        for var1, word1 in assignment.items():
            for var2, word2 in assignment.items():
                if var1 == var2:
                    continue
                overlap = self.crossword.overlaps[var1, var2]
                if not overlap:
                    continue
                if overlap:
                    i, j = overlap
                    if word1[i] != word2[j]:
                        return False
        return True

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """

        pairs = []

        # For each word in the variable's domain
        for word in self.domains[var]:
            counter = 0

            # Check neighbors that are not assigned yet
            for neighbor in self.crossword.neighbors(var):
                if neighbor in assignment:
                    continue

                # Get the overlapping positions between var and neighbor
                overlap = self.crossword.overlaps[(var, neighbor)]
                (i, j) = overlap

                # Count how many values in neighbor's domain are ruled out by this word
                for neighbor_word in self.domains[neighbor]:
                    if word[i] != neighbor_word[j]:
                        counter += 1

            # Save the word and how many values it rules out
            pairs.append((word, counter))

        # Sort words by fewest ruled out neighbor values
        pairs.sort(key=lambda x: x[1])

        # Return sorted words only
        return [word for word, _ in pairs]
                


    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """

        best_var = None
        best_domain_size = float('infinity')
        best_degree = -1
        
        # Loop throught variables
        for var in self.domains:

            # Skip if already assigned
            if var in assignment:
                continue

            # Get var domain length
            length = len(self.domains[var])

            # Check if length is less then best one found
            if length < best_domain_size:
                best_var = var
                best_domain_size = length
                best_degree = sum(1 for neighbor in self.crossword.neighbors(var) if neighbor not in assignment)

            elif length == best_domain_size:
                degree = sum(1 for neighbor in self.crossword.neighbors(var) if neighbor not in assignment)
                
                if degree > best_degree:
                    best_var = var
                    best_degree = degree

        return best_var


    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        
        # If assignment is complete, return it
        if self.assignment_complete(assignment):
            return assignment

        # Select an unassigned variable
        var = self.select_unassigned_variable(assignment)

        # For each possible word for that variable
        for value in self.order_domain_values(var, assignment):
            # Check if assigning value to var is consistent
            if self.consistent({**assignment, var: value}):
                # Assign the word
                assignment[var] = value

                # Recurse
                result = self.backtrack(assignment)
                if result is not None:
                    return result

                # Undo assignment if recursion failed
                del assignment[var]

        # No solution found for this variable
        return None


def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
