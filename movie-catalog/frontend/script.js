// ==========================================
// Movie Catalog Application
// ==========================================
class MovieCatalogApp {
  constructor() {
    this.currentPage = 1;
    this.currentLimit = 20;
    this.currentSearch = '';
    this.currentFilters = {};
    this.currentSort = { sortBy: 'created_at', sortOrder: 'DESC' };
    this.currentView = 'grid';
    this.movies = [];
    this.totalPages = 1;
    this.isLoading = false;
    this.editingMovie = null;
    this.searchTimeout = null;
    this.confirmCallback = null;

    this.API_BASE_URL = '/api';

    this.init();
  }

  // ==========================================
  // Initialization
  // ==========================================
  init() {
    this.bindEvents();
    this.loadMovies();
    this.loadStats();
    this.populateYearFilter();
    this.initEnhancedSearch();
  }

  bindEvents() {
    // Header actions
    document.getElementById('addMovieBtn').addEventListener('click', () => this.showAddMovieModal());

    // Search and filters
    document.getElementById('searchBtn').addEventListener('click', () => this.handleSearch());
    document.getElementById('searchInput').addEventListener('keypress', (e) => {
      if (e.key === 'Enter') this.handleSearch();
    });

    // Filter changes
    document.getElementById('genreFilter').addEventListener('change', () => this.handleFilterChange());
    document.getElementById('yearFilter').addEventListener('change', () => this.handleFilterChange());
    document.getElementById('sortBy').addEventListener('change', () => this.handleSortChange());

    // View toggle
    document.querySelectorAll('.view-btn').forEach(btn => {
      btn.addEventListener('click', (e) => this.handleViewChange(e.target.dataset.view));
    });

    // Pagination
    document.getElementById('prevPage').addEventListener('click', () => this.changePage(this.currentPage - 1));
    document.getElementById('nextPage').addEventListener('click', () => this.changePage(this.currentPage + 1));

    // Modal events
    document.getElementById('closeModal').addEventListener('click', () => this.hideModal('movieModal'));
    document.getElementById('cancelBtn').addEventListener('click', () => this.hideModal('movieModal'));
    document.getElementById('movieForm').addEventListener('submit', (e) => this.handleMovieSubmit(e));

    // Details modal events
    document.getElementById('closeDetailsModal').addEventListener('click', () => this.hideModal('detailsModal'));
    document.getElementById('editMovieBtn').addEventListener('click', () => this.editCurrentMovie());
    document.getElementById('deleteMovieBtn').addEventListener('click', () => this.confirmDeleteMovie());

    // Confirmation modal
    document.getElementById('cancelConfirm').addEventListener('click', () => this.hideModal('confirmModal'));
    document.getElementById('confirmAction').addEventListener('click', () => this.executeConfirmAction());

    // Close modals on overlay click
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
          this.hideModal(overlay.id);
        }
      });
    });

    // ESC key to close modals
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay.show').forEach(modal => {
          this.hideModal(modal.id);
        });
      }
    });
  }

  // ==========================================
  // API Methods
  // ==========================================
  async apiCall(endpoint, options = {}) {
    try {
      const url = endpoint.startsWith('http') ? endpoint : `${this.API_BASE_URL}${endpoint}`;
      
      const defaultOptions = {
        headers: {
          'Content-Type': 'application/json; charset=utf-8',
        },
      };

      const response = await fetch(url, { ...defaultOptions, ...options });
      
      if (!response.ok) {
        const error = await response.json().catch(() => ({ message: 'Network error' }));
        throw new Error(error.message || `HTTP ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error('API Error:', error);
      this.showToast('error', 'Erro de API', error.message);
      throw error;
    }
  }

  async loadMovies() {
    if (this.isLoading) return;

    this.showLoading();
    this.isLoading = true;

    try {
      const params = new URLSearchParams({
        page: this.currentPage,
        limit: this.currentLimit,
        sortBy: this.currentSort.sortBy,
        sortOrder: this.currentSort.sortOrder,
      });

      if (this.currentSearch) {
        params.append('search', this.currentSearch);
      }

      Object.entries(this.currentFilters).forEach(([key, value]) => {
        if (value) params.append(key, value);
      });

      const data = await this.apiCall(`/movies?${params.toString()}`);
      
      this.movies = data.movies;
      this.totalPages = data.totalPages;
      this.currentPage = data.currentPage;

      this.renderMovies();
      this.updatePagination(data);
      this.updateGenreFilter();

      if (this.movies.length === 0) {
        this.showEmptyState();
      } else {
        this.hideEmptyState();
      }

    } catch (error) {
      this.showErrorState('Erro ao carregar filmes: ' + error.message);
    } finally {
      this.hideLoading();
      this.isLoading = false;
    }
  }

  async loadStats() {
    try {
      const stats = await this.apiCall('/movies/stats/summary');
      this.updateStats(stats);
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  }

  async saveMovie(movieData) {
    try {
      if (this.editingMovie) {
        await this.apiCall(`/movies/${this.editingMovie.id}`, {
          method: 'PUT',
          body: JSON.stringify(movieData),
        });
        
        this.showToast('success', 'Sucesso!', 'Filme atualizado com sucesso');
      } else {
        await this.apiCall('/movies', {
          method: 'POST',
          body: JSON.stringify(movieData),
        });
        
        this.showToast('success', 'Sucesso!', 'Filme adicionado com sucesso');
      }

      this.hideModal('movieModal');
      this.loadMovies();
      this.loadStats();
    } catch (error) {
      this.showToast('error', 'Erro', 'Falha ao salvar filme: ' + error.message);
    }
  }

  async deleteMovie(movieId) {
    try {
      await this.apiCall(`/movies/${movieId}`, {
        method: 'DELETE',
      });
      
      this.showToast('success', 'Sucesso!', 'Filme removido com sucesso');
      this.hideModal('detailsModal');
      this.hideModal('confirmModal');
      this.loadMovies();
      this.loadStats();
    } catch (error) {
      this.showToast('error', 'Erro', 'Falha ao remover filme: ' + error.message);
    }
  }

  async getMovieDetails(movieId) {
    try {
      const movie = await this.apiCall(`/movies/${movieId}`);
      return movie;
    } catch (error) {
      this.showToast('error', 'Erro', 'Falha ao carregar detalhes do filme');
      return null;
    }
  }

  // ==========================================
  // Event Handlers
  // ==========================================
  handleSearch() {
    this.currentSearch = document.getElementById('searchInput').value.trim();
    this.currentPage = 1;
    this.loadMovies();
  }

  handleFilterChange() {
    this.currentFilters = {
      genre: document.getElementById('genreFilter').value,
      year: document.getElementById('yearFilter').value,
    };
    this.currentPage = 1;
    this.loadMovies();
  }

  handleSortChange() {
    const sortBy = document.getElementById('sortBy').value;
    this.currentSort.sortBy = sortBy;
    this.loadMovies();
  }

  handleViewChange(view) {
    this.currentView = view;
    
    document.querySelectorAll('.view-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.view === view);
    });

    const gridElement = document.getElementById('moviesGrid');
    const listElement = document.getElementById('moviesList');
    
    if (gridElement) gridElement.classList.toggle('hidden', view !== 'grid');
    if (listElement) listElement.classList.toggle('hidden', view !== 'list');

    this.renderMovies();
  }

  changePage(newPage) {
    if (newPage >= 1 && newPage <= this.totalPages) {
      this.currentPage = newPage;
      this.loadMovies();
      window.scrollTo(0, 0);
    }
  }

  validateMovieForm(formData) {
    const errors = [];
    
    if (!formData.get('title')?.trim()) {
      errors.push('Título é obrigatório');
    }
    
    if (!formData.get('director')?.trim()) {
      errors.push('Diretor é obrigatório');
    }
    
    const year = parseInt(formData.get('year'));
    if (!year || year < 1888 || year > new Date().getFullYear() + 5) {
      errors.push('Ano deve estar entre 1888 e ' + (new Date().getFullYear() + 5));
    }
    
    if (!formData.get('genre')?.trim()) {
      errors.push('Gênero é obrigatório');
    }
    
    const rating = parseFloat(formData.get('rating'));
    if (rating && (rating < 0 || rating > 10)) {
      errors.push('Avaliação deve estar entre 0 e 10');
    }
    
    const duration = parseInt(formData.get('duration'));
    if (duration && (duration < 1 || duration > 999)) {
      errors.push('Duração deve estar entre 1 e 999 minutos');
    }
    
    const posterUrl = formData.get('poster_url')?.trim();
    if (posterUrl && !this.isValidUrl(posterUrl)) {
      errors.push('URL do poster deve ser uma URL válida');
    }
    
    return errors;
  }

  handleMovieSubmit(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const errors = this.validateMovieForm(formData);
    
    // Clear previous errors
    document.querySelectorAll('.form-error').forEach(el => el.remove());
    
    if (errors.length > 0) {
      // Show validation errors
      const errorContainer = document.createElement('div');
      errorContainer.className = 'form-error';
      errorContainer.style.cssText = `
        background: #fee;
        border: 1px solid #fcc;
        color: #d00;
        padding: 10px;
        margin-bottom: 15px;
        border-radius: 4px;
      `;
      errorContainer.innerHTML = '<ul>' + errors.map(err => `<li>${err}</li>`).join('') + '</ul>';
      
      e.target.insertBefore(errorContainer, e.target.firstChild);
      return;
    }
    
    // Process valid form data
    const movieData = {};
    for (const [key, value] of formData.entries()) {
      const trimmedValue = value.trim();
      console.log(`DEBUG: Field ${key} = "${value}" → trimmed: "${trimmedValue}"`);
      if (trimmedValue) {
        if (['year', 'duration', 'budget', 'box_office'].includes(key)) {
          movieData[key] = parseInt(trimmedValue);
        } else if (key === 'rating') {
          movieData[key] = parseFloat(trimmedValue);
        } else {
          movieData[key] = trimmedValue;
        }
      }
      // Não enviar campos vazios para evitar erro de validação no backend
    }
    
    console.log('DEBUG: Final movieData to send:', JSON.stringify(movieData, null, 2));
    
    this.saveMovie(movieData);
  }

  // ==========================================
  // UI Rendering Methods
  // ==========================================
  renderMovies() {
    if (this.currentView === 'grid') {
      this.renderMoviesGrid();
    } else {
      this.renderMoviesList();
    }
  }

  renderMoviesGrid() {
    const container = document.getElementById('moviesGrid');
    if (!container) return;
    
    container.innerHTML = '';

    this.movies.forEach(movie => {
      const movieCard = this.createMovieCard(movie);
      container.appendChild(movieCard);
    });
  }

  renderMoviesList() {
    const container = document.getElementById('moviesList');
    if (!container) {
      // Create list container if it doesn't exist
      const gridContainer = document.getElementById('moviesGrid');
      if (gridContainer && gridContainer.parentNode) {
        const listContainer = document.createElement('div');
        listContainer.id = 'moviesList';
        listContainer.className = 'movies-list hidden';
        gridContainer.parentNode.insertBefore(listContainer, gridContainer.nextSibling);
      } else {
        return;
      }
    }

    const listContainer = document.getElementById('moviesList');
    listContainer.innerHTML = '';

    this.movies.forEach(movie => {
      const movieItem = this.createMovieListItem(movie);
      listContainer.appendChild(movieItem);
    });
  }

  createMovieCard(movie) {
    const card = document.createElement('div');
    card.className = 'movie-card';
    card.addEventListener('click', () => this.showMovieDetails(movie));

    card.innerHTML = `
      <div class="movie-poster">
        ${movie.poster_url 
          ? `<img src="${movie.poster_url}" alt="${movie.title}" loading="lazy" onerror="this.parentNode.innerHTML='🎬'">` 
          : '<span>🎬</span>'
        }
      </div>
      <div class="movie-info">
        <h3 class="movie-title">${this.escapeHtml(movie.title)}</h3>
        <div class="movie-director">Por ${this.escapeHtml(movie.director)}</div>
        <div class="movie-meta">
          <span class="movie-year">${movie.year}</span>
          ${movie.rating ? `<span class="movie-rating">⭐ ${movie.rating}</span>` : ''}
        </div>
        <span class="movie-genre">${this.escapeHtml(movie.genre)}</span>
      </div>
    `;

    return card;
  }

  createMovieListItem(movie) {
    const item = document.createElement('div');
    item.className = 'movie-list-item';
    item.style.cssText = `
      display: flex;
      align-items: center;
      padding: 15px;
      border: 1px solid #e0e0e0;
      border-radius: 8px;
      margin-bottom: 10px;
      background: white;
      cursor: pointer;
      transition: box-shadow 0.2s;
    `;
    
    item.addEventListener('click', () => this.showMovieDetails(movie));

    item.innerHTML = `
      <div class="movie-list-poster" style="width: 60px; height: 90px; margin-right: 15px; background: #f0f0f0; border-radius: 4px; display: flex; align-items: center; justify-content: center;">
        ${movie.poster_url 
          ? `<img src="${movie.poster_url}" alt="${movie.title}" loading="lazy" style="width: 100%; height: 100%; object-fit: cover; border-radius: 4px;" onerror="this.parentNode.innerHTML='🎬'">` 
          : '<span style="font-size: 24px;">🎬</span>'
        }
      </div>
      <div class="movie-list-info" style="flex: 1;">
        <div class="movie-list-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <h3 class="movie-list-title" style="margin: 0; font-size: 18px; font-weight: 600;">${this.escapeHtml(movie.title)}</h3>
          ${movie.rating ? `<span class="movie-list-rating" style="background: #ffd700; color: #333; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 500;">⭐ ${movie.rating}</span>` : ''}
        </div>
        <div class="movie-list-meta" style="display: flex; gap: 15px; margin-bottom: 8px; font-size: 14px; color: #666;">
          <span class="movie-director">📽️ ${this.escapeHtml(movie.director)}</span>
          <span class="movie-year">📅 ${movie.year}</span>
          <span class="movie-genre">🎭 ${this.escapeHtml(movie.genre)}</span>
          ${movie.duration ? `<span class="movie-duration">⏱️ ${movie.duration}min</span>` : ''}
        </div>
        ${movie.description ? `
          <div class="movie-list-description" style="font-size: 14px; color: #888; line-height: 1.4;">
            ${this.escapeHtml(movie.description).substring(0, 150)}${movie.description.length > 150 ? '...' : ''}
          </div>
        ` : ''}
      </div>
    `;

    return item;
  }

  updateStats(stats) {
    const totalMoviesEl = document.getElementById('totalMovies');
    const avgRatingEl = document.getElementById('avgRating');
    const topGenreEl = document.getElementById('topGenre');
    const recentYearEl = document.getElementById('recentYear');

    if (totalMoviesEl) totalMoviesEl.textContent = stats.totalMovies || 0;
    if (avgRatingEl) avgRatingEl.textContent = stats.averageRating || '0.0';
    if (topGenreEl) topGenreEl.textContent = stats.topGenres?.[0]?.genre || '-';
    if (recentYearEl) recentYearEl.textContent = stats.recentYears?.[0]?.year || '-';
  }

  updatePagination(data) {
    const pageInfoEl = document.getElementById('pageInfo');
    const prevPageEl = document.getElementById('prevPage');
    const nextPageEl = document.getElementById('nextPage');

    if (pageInfoEl) pageInfoEl.textContent = `Página ${data.currentPage} de ${data.totalPages}`;
    if (prevPageEl) prevPageEl.disabled = !data.hasPrevPage;
    if (nextPageEl) nextPageEl.disabled = !data.hasNextPage;
  }

  updateGenreFilter() {
    const genreFilter = document.getElementById('genreFilter');
    if (!genreFilter) return;

    const currentValue = genreFilter.value;
    const genres = [...new Set(this.movies.map(movie => movie.genre))].sort();
    
    // Clear existing options (except "Todos os gêneros")
    while (genreFilter.children.length > 1) {
      genreFilter.removeChild(genreFilter.lastChild);
    }
    
    // Add genre options
    genres.forEach(genre => {
      const option = document.createElement('option');
      option.value = genre;
      option.textContent = genre;
      genreFilter.appendChild(option);
    });
    
    // Restore selected value
    genreFilter.value = currentValue;
  }

  populateYearFilter() {
    const yearFilter = document.getElementById('yearFilter');
    if (!yearFilter) return;

    const currentYear = new Date().getFullYear();
    
    for (let year = currentYear; year >= 1900; year--) {
      const option = document.createElement('option');
      option.value = year;
      option.textContent = year;
      yearFilter.appendChild(option);
    }
  }

  // ==========================================
  // Modal Management
  // ==========================================
  showAddMovieModal() {
    this.editingMovie = null;
    const modalTitle = document.getElementById('modalTitle');
    if (modalTitle) modalTitle.textContent = 'Adicionar Filme';
    
    const form = document.getElementById('movieForm');
    if (form) form.reset();
    
    this.showModal('movieModal');
  }

  async showEditMovieModal(movie) {
    this.editingMovie = movie;
    const modalTitle = document.getElementById('modalTitle');
    if (modalTitle) modalTitle.textContent = 'Editar Filme';
    
    // Populate form with movie data
    const form = document.getElementById('movieForm');
    if (form) {
      Object.entries(movie).forEach(([key, value]) => {
        const input = form.querySelector(`[name="${key}"]`);
        if (input && value !== null) {
          input.value = value;
        }
      });
    }
    
    this.showModal('movieModal');
  }

  async showMovieDetails(movie) {
    this.showLoading();
    
    const fullMovie = await this.getMovieDetails(movie.id);
    if (!fullMovie) {
      this.hideLoading();
      return;
    }

    this.editingMovie = fullMovie;
    const detailsTitle = document.getElementById('detailsTitle');
    if (detailsTitle) detailsTitle.textContent = fullMovie.title;
    
    const detailsContainer = document.getElementById('movieDetails');
    if (detailsContainer) {
      detailsContainer.innerHTML = this.createMovieDetailsHTML(fullMovie);
    }
    
    this.hideLoading();
    this.showModal('detailsModal');
  }

  createMovieDetailsHTML(movie) {
    return `
      <div class="movie-details-grid" style="display: grid; grid-template-columns: auto 1fr; gap: 20px; margin-bottom: 20px;">
        <div class="movie-details-poster" style="width: 150px;">
          ${movie.poster_url 
            ? `<img src="${movie.poster_url}" alt="${movie.title}" style="width: 100%; border-radius: 8px;" onerror="this.parentNode.innerHTML='<div style=\\'width:150px;height:225px;background:#f0f0f0;display:flex;align-items:center;justify-content:center;border-radius:8px;font-size:48px;\\'>🎬</div>'">` 
            : '<div style="width:150px;height:225px;background:#f0f0f0;display:flex;align-items:center;justify-content:center;border-radius:8px;font-size:48px;">🎬</div>'
          }
        </div>
        <div class="movie-details-info">
          <h1 style="margin: 0 0 20px 0; font-size: 28px;">${this.escapeHtml(movie.title)}</h1>
          <div class="movie-details-meta" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Diretor:</span>
              <span class="detail-value">${this.escapeHtml(movie.director)}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Ano:</span>
              <span class="detail-value">${movie.year}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Gênero:</span>
              <span class="detail-value">${this.escapeHtml(movie.genre)}</span>
            </div>
            ${movie.rating ? `
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Avaliação:</span>
              <span class="detail-value">⭐ ${movie.rating}/10</span>
            </div>
            ` : ''}
            ${movie.duration ? `
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Duração:</span>
              <span class="detail-value">${movie.duration} minutos</span>
            </div>
            ` : ''}
            ${movie.country ? `
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">País:</span>
              <span class="detail-value">${this.escapeHtml(movie.country)}</span>
            </div>
            ` : ''}
            ${movie.language ? `
            <div class="detail-item">
              <span class="detail-label" style="font-weight: 600; color: #666;">Idioma:</span>
              <span class="detail-value">${this.escapeHtml(movie.language)}</span>
            </div>
            ` : ''}
          </div>
        </div>
      </div>
      ${movie.description ? `
      <div class="movie-description" style="margin-top: 20px;">
        <h3 style="margin-bottom: 10px;">Sinopse</h3>
        <p style="line-height: 1.6; color: #555;">${this.escapeHtml(movie.description)}</p>
      </div>
      ` : ''}
    `;
  }

  editCurrentMovie() {
    this.hideModal('detailsModal');
    this.showEditMovieModal(this.editingMovie);
  }

  confirmDeleteMovie() {
    const confirmMessage = document.getElementById('confirmMessage');
    if (confirmMessage) {
      confirmMessage.textContent = `Tem certeza que deseja remover o filme "${this.editingMovie.title}"?`;
    }
    
    this.confirmCallback = () => this.deleteMovie(this.editingMovie.id);
    this.showModal('confirmModal');
  }

  executeConfirmAction() {
    if (this.confirmCallback) {
      this.confirmCallback();
      this.confirmCallback = null;
    }
  }

  showModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.add('show');
      document.body.style.overflow = 'hidden';
      
      // Focus management
      const firstInput = modal.querySelector('input, textarea, button');
      if (firstInput) {
        setTimeout(() => firstInput.focus(), 100);
      }
    }
  }

  hideModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.remove('show');
      document.body.style.overflow = '';
    }
  }

  // ==========================================
  // Loading & State Management
  // ==========================================
  showLoading() {
    const loadingOverlay = document.getElementById('loadingOverlay');
    if (loadingOverlay) loadingOverlay.classList.add('show');
  }

  hideLoading() {
    const loadingOverlay = document.getElementById('loadingOverlay');
    if (loadingOverlay) loadingOverlay.classList.remove('show');
  }

  showEmptyState() {
    const emptyState = document.getElementById('emptyState');
    const errorState = document.getElementById('errorState');
    if (emptyState) emptyState.classList.remove('hidden');
    if (errorState) errorState.classList.add('hidden');
  }

  hideEmptyState() {
    const emptyState = document.getElementById('emptyState');
    if (emptyState) emptyState.classList.add('hidden');
  }

  showErrorState(message) {
    const errorMessage = document.getElementById('errorMessage');
    const errorState = document.getElementById('errorState');
    const emptyState = document.getElementById('emptyState');
    
    if (errorMessage) errorMessage.textContent = message;
    if (errorState) errorState.classList.remove('hidden');
    if (emptyState) emptyState.classList.add('hidden');
  }

  // ==========================================
  // Toast Notifications
  // ==========================================
  showToast(type, title, message) {
    let container = document.getElementById('toastContainer');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toastContainer';
      container.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 10000;
      `;
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.style.cssText = `
      background: white;
      border: 1px solid #ddd;
      border-radius: 8px;
      padding: 15px;
      margin-bottom: 10px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
      min-width: 300px;
      animation: slideInRight 0.3s ease;
    `;
    
    const colors = {
      success: '#4CAF50',
      error: '#f44336',
      warning: '#ff9800',
      info: '#2196F3'
    };
    
    const icons = {
      success: '✅',
      error: '❌',
      warning: '⚠️',
      info: 'ℹ️'
    };

    toast.innerHTML = `
      <div style="display: flex; align-items: center; gap: 10px;">
        <span style="font-size: 20px;">${icons[type] || 'ℹ️'}</span>
        <div style="flex: 1;">
          <div style="font-weight: 600; color: ${colors[type]}; margin-bottom: 4px;">${title}</div>
          <div style="font-size: 14px; color: #666;">${message}</div>
        </div>
        <button onclick="this.parentNode.parentNode.remove()" style="background: none; border: none; font-size: 18px; cursor: pointer; color: #999;">×</button>
      </div>
    `;

    container.appendChild(toast);

    // Auto-remove after 5 seconds
    setTimeout(() => {
      if (toast.parentNode) {
        toast.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
          if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
          }
        }, 300);
      }
    }, 5000);
  }

  // ==========================================
  // Enhanced Features
  // ==========================================
  initEnhancedSearch() {
    const searchInput = document.getElementById('searchInput');
    if (!searchInput) return;
    
    // Real-time search with debounce
    searchInput.addEventListener('input', () => {
      if (this.searchTimeout) {
        clearTimeout(this.searchTimeout);
      }
      
      this.searchTimeout = setTimeout(() => {
        this.handleSearch();
      }, 500);
    });
  }

  exportMovies() {
    if (this.movies.length === 0) {
      this.showToast('warning', 'Aviso', 'Nenhum filme para exportar');
      return;
    }

    const csvContent = this.convertToCSV(this.movies);
    this.downloadCSV(csvContent, 'movies-catalog.csv');
    this.showToast('success', 'Sucesso', 'Catálogo exportado com sucesso!');
  }

  convertToCSV(movies) {
    const headers = ['Título', 'Diretor', 'Ano', 'Gênero', 'Avaliação', 'Duração', 'País', 'Idioma'];
    const rows = movies.map(movie => [
      movie.title,
      movie.director,
      movie.year,
      movie.genre,
      movie.rating || '',
      movie.duration || '',
      movie.country || '',
      movie.language || ''
    ]);
    
    const csvContent = [headers, ...rows]
      .map(row => row.map(field => `"${(field || '').toString().replace(/"/g, '""')}"`).join(','))
      .join('\n');
      
    return csvContent;
  }

  downloadCSV(csvContent, filename) {
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    
    if (link.download !== undefined) {
      const url = URL.createObjectURL(blob);
      link.setAttribute('href', url);
      link.setAttribute('download', filename);
      link.style.visibility = 'hidden';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  }

  // ==========================================
  // Utility Methods
  // ==========================================
  isValidUrl(string) {
    try {
      new URL(string);
      return true;
    } catch (_) {
      return false;
    }
  }

  escapeHtml(text) {
    if (!text) return '';
    const map = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;'
    };
    return text.toString().replace(/[&<>"']/g, (m) => map[m]);
  }

  formatDate(dateString) {
    return new Date(dateString).toLocaleDateString('pt-BR');
  }

  formatCurrency(amount) {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'USD'
    }).format(amount);
  }

  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }
}

// ==========================================
// Application Initialization
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
  window.movieApp = new MovieCatalogApp();
  
  // Initialize enhanced features after a short delay
  setTimeout(() => {
    if (window.movieApp) {
      // Add export button if not exists
      const headerContent = document.querySelector('.header-content');
      if (headerContent && !document.getElementById('exportBtn')) {
        const exportBtn = document.createElement('button');
        exportBtn.id = 'exportBtn';
        exportBtn.className = 'btn btn-secondary';
        exportBtn.innerHTML = '📤 Exportar CSV';
        exportBtn.style.marginLeft = '10px';
        exportBtn.addEventListener('click', () => window.movieApp.exportMovies());
        headerContent.appendChild(exportBtn);
      }
    }
  }, 100);
});

// ==========================================
// Service Worker Registration (PWA) - DISABLED AND UNREGISTERED
// ==========================================
if ('serviceWorker' in navigator) {
  window.addEventListener('load', async () => {
    try {
      // Unregister any existing service workers
      const registrations = await navigator.serviceWorker.getRegistrations();
      for (let registration of registrations) {
        console.log('Unregistering SW:', registration);
        await registration.unregister();
      }
      console.log('All service workers unregistered');
    } catch (error) {
      console.log('Error unregistering SW:', error);
    }
  });
}

// ==========================================
// Global Error Handling
// ==========================================
window.addEventListener('error', (event) => {
  console.error('Global error:', event.error);
  if (window.movieApp) {
    window.movieApp.showToast('error', 'Erro', 'Ocorreu um erro inesperado');
  }
});

window.addEventListener('unhandledrejection', (event) => {
  console.error('Unhandled promise rejection:', event.reason);
  if (window.movieApp) {
    window.movieApp.showToast('error', 'Erro', 'Falha na operação');
  }
});

// ==========================================
// Keyboard Shortcuts
// ==========================================
document.addEventListener('keydown', (e) => {
  // Ctrl/Cmd + K to focus search
  if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
    e.preventDefault();
    const searchInput = document.getElementById('searchInput');
    if (searchInput) searchInput.focus();
  }
  
  // Ctrl/Cmd + N to add new movie
  if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
    e.preventDefault();
    const addBtn = document.getElementById('addMovieBtn');
    if (addBtn) addBtn.click();
  }
});

// ==========================================
// CSS Animations (inject if not exists)
// ==========================================
if (!document.getElementById('movie-app-styles')) {
  const additionalStyles = `
@keyframes slideInRight {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

@keyframes slideOutRight {
  from {
    transform: translateX(0);
    opacity: 1;
  }
  to {
    transform: translateX(100%);
    opacity: 0;
  }
}

.movie-list-item:hover .btn-icon {
  opacity: 1;
}

.btn-icon {
  opacity: 0.7;
  transition: opacity 0.2s;
}

.btn-icon:hover {
  opacity: 1;
  transform: scale(1.1);
}
`;

  const styleSheet = document.createElement('style');
  styleSheet.id = 'movie-app-styles';
  styleSheet.textContent = additionalStyles;
  document.head.appendChild(styleSheet);
}

console.log('Movie Catalog App loaded successfully! 🎬');