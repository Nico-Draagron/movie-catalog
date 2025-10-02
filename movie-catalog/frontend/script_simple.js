// SUPER SIMPLE MOVIE APP - NO COMPLICATIONS
let movies = [];

// Load movies immediately
loadMovies();

async function loadMovies() {
    console.log('Starting loadMovies...');
    
    try {
        console.log('Fetching from /api/movies');
        const response = await fetch('/api/movies');
        console.log('Response received:', response);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        console.log('Data parsed:', data);
        
        movies = data.movies || [];
        displayMovies();
        
    } catch (error) {
        console.error('Fetch error:', error);
        document.getElementById('movies-container').innerHTML = `
            <div style="color: red; padding: 20px; text-align: center;">
                <h2>ERRO: ${error.message}</h2>
                <p>Não foi possível carregar os filmes</p>
            </div>
        `;
    }
}

function displayMovies() {
    console.log('Displaying movies:', movies);
    
    const container = document.getElementById('movies-container');
    
    if (movies.length === 0) {
        container.innerHTML = '<p>Nenhum filme encontrado</p>';
        return;
    }
    
    const html = movies.map(movie => `
        <div style="border: 1px solid #ccc; padding: 15px; margin: 10px; border-radius: 5px;">
            <h3>${movie.title}</h3>
            <p><strong>Diretor:</strong> ${movie.director}</p>
            <p><strong>Ano:</strong> ${movie.year}</p>
            <p><strong>Gênero:</strong> ${movie.genre}</p>
            ${movie.rating ? `<p><strong>Nota:</strong> ${movie.rating}/10</p>` : ''}
            ${movie.description ? `<p><strong>Descrição:</strong> ${movie.description}</p>` : ''}
        </div>
    `).join('');
    
    container.innerHTML = html;
}

// Add movie form handler
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('movie-form');
    if (form) {
        form.addEventListener('submit', addMovie);
    }
});

async function addMovie(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const movieData = {
        title: formData.get('title'),
        director: formData.get('director'),
        year: parseInt(formData.get('year')),
        genre: formData.get('genre'),
        rating: formData.get('rating') ? parseFloat(formData.get('rating')) : null,
        description: formData.get('description') || null
    };
    
    console.log('Adding movie:', movieData);
    
    try {
        const response = await fetch('/api/movies', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(movieData)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const newMovie = await response.json();
        console.log('Movie added:', newMovie);
        
        // Reload movies
        loadMovies();
        
        // Clear form
        event.target.reset();
        
        alert('Filme adicionado com sucesso!');
        
    } catch (error) {
        console.error('Add movie error:', error);
        alert('Erro ao adicionar filme: ' + error.message);
    }
}

console.log('Simple movie script loaded');